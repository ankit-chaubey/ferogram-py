# Choosing a quality, photo size or thumbnail: parsing, selection, the request that
# goes on the wire, and the helpers that list what is available.

from __future__ import annotations

import asyncio
import importlib
import logging
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import support  # noqa: E402

support.install()

tl = importlib.import_module("ferogram.raw.tl")
schema = importlib.import_module("ferogram.raw.generated._tl_schema")
Client = importlib.import_module("ferogram.client").Client
Message = importlib.import_module("ferogram.types").Message
quality = importlib.import_module("ferogram.quality")
media_location = importlib.import_module("ferogram.methods.media.locate").media_location
TransferLimits = importlib.import_module("ferogram").TransferLimits


def run(coro):
    return asyncio.run(coro)


def video(i, w, h, size, thumbs=None):
    doc = {"_": "document", "id": i, "access_hash": 1, "file_reference": b"r", "dc_id": 2, "size": size,
           "attributes": [{"_": "documentAttributeVideo", "w": w, "h": h, "duration": 5}]}
    if thumbs:
        doc["thumbs"] = thumbs
    return doc


def thumb(kind, w, h, size):
    return {"_": "photoSize", "type": kind, "w": w, "h": h, "size": size}


STRIPPED = {"_": "photoStrippedSize", "type": "i", "bytes": b"x"}
VIDEO = {"_": "messageMediaDocument", "document": video(1, 1920, 1080, 50),
         "alt_documents": [video(2, 1280, 720, 20), video(3, 640, 360, 6)]}
PHOTO = {"_": "messageMediaPhoto", "photo": {
    "id": 9, "access_hash": 3, "file_reference": b"r", "dc_id": 4, "sizes": [
        STRIPPED, thumb("s", 90, 90, 900), thumb("m", 320, 320, 5000), thumb("x", 800, 800, 90000),
        {"_": "photoSizeProgressive", "type": "y", "w": 1280, "h": 1280, "sizes": [5000, 40000, 200000]}]}}
FILE = {"_": "messageMediaDocument", "document": {
    "_": "document", "id": 7, "access_hash": 1, "file_reference": b"r", "dc_id": 3, "size": 1000,
    "attributes": [], "thumbs": [STRIPPED, thumb("s", 90, 90, 700), thumb("m", 320, 320, 3000)]}}


def test_parse_quality_accepts_names_heights_and_size_letters():
    assert quality.parse_quality("HIGHEST") == "highest"
    assert quality.parse_quality(720) == 720
    assert quality.parse_quality("720p") == 720
    assert quality.parse_quality("1080P") == 1080
    assert quality.parse_quality("m") == "m"


@pytest.mark.parametrize("bad", [0, -5, True, "", "fast", "720x", 3.5, None])
def test_parse_quality_rejects_everything_else(bad):
    with pytest.raises(ValueError, match="unknown quality"):
        quality.parse_quality(bad)


def test_parse_thumb():
    assert quality.parse_thumb(None) is None and quality.parse_thumb(False) is None
    assert quality.parse_thumb(True) == "highest"
    assert quality.parse_thumb("Lowest") == "lowest"
    assert quality.parse_thumb("m") == "m"
    with pytest.raises(ValueError, match="unknown thumb"):
        quality.parse_thumb("big thumbnail")


@pytest.mark.parametrize("wanted, doc_id", [
    (720, 2), ("720p", 2), (1000, 2), (1080, 1), (4000, 1), (400, 3), (200, 3),
])
def test_a_height_picks_the_tallest_variant_that_fits(wanted, doc_id):
    assert quality._resolve_quality_document(VIDEO, wanted)["id"] == doc_id


def test_named_video_qualities_are_unchanged():
    pick = quality._resolve_quality_document
    assert pick(VIDEO, "original")["id"] == 1
    assert pick(VIDEO, "highest")["id"] == 1
    assert pick(VIDEO, "lowest")["id"] == 3


def test_a_height_on_media_without_variants_uses_the_file():
    assert quality._resolve_quality_document(FILE, 720)["id"] == 7


def test_a_photo_size_letter_is_refused_for_files():
    with pytest.raises(ValueError, match="photo size"):
        quality._resolve_quality_document(VIDEO, "m")


def test_photo_highest_and_original_are_the_largest_size():
    for q in ("original", "highest"):
        assert quality.pick_photo_size(PHOTO["photo"], q)["type"] == "y"


def test_photo_lowest_skips_sizes_stored_in_the_message():
    assert quality.pick_photo_size(PHOTO["photo"], "lowest")["type"] == "s"


def test_a_specific_photo_size():
    assert quality.pick_photo_size(PHOTO["photo"], "m")["type"] == "m"


def test_photo_size_errors_are_specific():
    with pytest.raises(ValueError, match="inside the message"):
        quality.pick_photo_size(PHOTO["photo"], "i")
    with pytest.raises(ValueError, match="available: s, m, x, y"):
        quality.pick_photo_size(PHOTO["photo"], "z")
    with pytest.raises(ValueError, match="for videos"):
        quality.pick_photo_size(PHOTO["photo"], 720)
    with pytest.raises(ValueError, match="no downloadable size"):
        quality.pick_photo_size({"sizes": [STRIPPED]}, "highest")


def test_thumbnail_selection():
    doc = FILE["document"]
    assert quality.pick_thumb(doc, "highest")["type"] == "m"
    assert quality.pick_thumb(doc, "lowest")["type"] == "s"
    assert quality.pick_thumb(doc, "s")["type"] == "s"
    with pytest.raises(ValueError, match="available: s, m"):
        quality.pick_thumb(doc, "z")
    with pytest.raises(ValueError, match="no downloadable thumbnail"):
        quality.pick_thumb({"thumbs": [STRIPPED]}, "highest")
    with pytest.raises(ValueError, match="no downloadable thumbnail"):
        quality.pick_thumb({}, "highest")


def test_available_qualities_lists_video_variants_and_photo_sizes():
    assert [q["height"] for q in quality.available_qualities(VIDEO)] == [360, 720, 1080]
    sizes = quality.available_qualities(PHOTO)
    assert [s["type"] for s in sizes] == ["s", "m", "x", "y"]
    assert sizes[-1] == {"type": "y", "width": 1280, "height": 1280, "size": 200000}
    assert quality.available_qualities(FILE) == []


def test_available_thumbs_lists_document_thumbnails_only():
    assert [t["type"] for t in quality.available_thumbs(FILE)] == ["s", "m"]
    assert quality.available_thumbs(PHOTO) == []
    assert quality.available_thumbs({"_": "messageMediaGeo"}) == []


def test_media_location_for_a_photo_size():
    loc, size, dc = media_location(PHOTO, "m", 2)
    assert loc["_"] == "inputPhotoFileLocation" and loc["thumb_size"] == "m"
    assert (size, dc) == (5000, 4)
    assert media_location(PHOTO, "original", 2)[0]["thumb_size"] == "y"
    assert media_location(PHOTO, "lowest", 2)[0]["thumb_size"] == "s"


def test_media_location_for_a_video_height():
    loc, size, dc = media_location(VIDEO, "720p", 9)
    assert loc["id"] == 2 and loc["thumb_size"] == "" and (size, dc) == (20, 2)


def test_media_location_for_a_thumbnail():
    loc, size, dc = media_location(FILE, "original", 2, thumb="m")
    assert loc["_"] == "inputDocumentFileLocation" and loc["id"] == 7 and loc["thumb_size"] == "m"
    assert (size, dc) == (3000, 3)
    assert media_location(FILE, "original", 2, thumb=True)[0]["thumb_size"] == "m"
    assert media_location(FILE, "original", 2, thumb="lowest")[1] == 700


def test_a_thumbnail_comes_from_the_chosen_variant():
    alt = video(2, 1280, 720, 20, thumbs=[thumb("m", 320, 180, 1234)])
    media = {"_": "messageMediaDocument", "document": video(1, 1920, 1080, 50), "alt_documents": [alt]}
    loc, size, _ = media_location(media, 720, 2, thumb=True)
    assert loc["id"] == 2 and size == 1234


def test_a_photo_has_no_separate_thumbnail():
    with pytest.raises(ValueError, match="no separate thumbnail"):
        media_location(PHOTO, "original", 2, thumb=True)


# ---- the request that actually goes out ----

class FakeConn:
    def __init__(self, size):
        self.content = bytes(i % 251 for i in range(size))

    async def rpc_call(self, request):
        import struct
        offset, limit = struct.unpack("<qi", request[-12:])
        return tl.serialize({"_": "upload.file", "type": {"_": "storage.fileUnknown"}, "mtime": 0,
                             "bytes": self.content[offset:offset + limit]}, schema._SCHEMA)


def make_client(size):
    c = Client.__new__(Client)
    c._log = logging.getLogger("ferogram-test")
    c._dc_id = 2
    c._transfer_limits = TransferLimits()
    conn = FakeConn(size)
    c._require_conn = lambda: conn
    return c


@pytest.fixture
def sent(monkeypatch):
    seen = []
    original = tl.serialize

    def record(obj, sch):
        if isinstance(obj, dict) and obj.get("_") == "upload.getFile":
            seen.append(obj["location"])
        return original(obj, sch)

    monkeypatch.setattr(tl, "serialize", record)
    return seen


def test_iter_download_asks_for_the_chosen_photo_size(sent):
    photo = {"_": "messageMediaPhoto", "photo": dict(PHOTO["photo"], dc_id=2)}

    async def go():
        return b"".join([c async for c in make_client(5000).iter_download(photo, quality="m")])

    data = run(go())
    assert len(data) == 5000
    assert sent and {loc["thumb_size"] for loc in sent} == {"m"}


def test_iter_download_asks_for_a_thumbnail(sent):
    media = {"_": "messageMediaDocument", "document": dict(FILE["document"], dc_id=2)}

    async def go():
        return b"".join([c async for c in make_client(700).iter_download(media, thumb="lowest")])

    assert len(run(go())) == 700
    assert {loc["thumb_size"] for loc in sent} == {"s"}


def test_iter_download_rejects_a_bad_quality_before_any_request(sent):
    async def go():
        return [c async for c in make_client(10).iter_download(PHOTO, quality="nope!")]

    with pytest.raises(ValueError, match="unknown quality"):
        run(go())
    assert not sent


def test_download_media_object_saves_the_chosen_size(sent, tmp_path):
    photo = {"_": "messageMediaPhoto", "photo": dict(PHOTO["photo"], dc_id=2)}
    client = make_client(900)
    out = run(client._download_media_object(photo, str(tmp_path / "small.jpg"), quality="lowest"))
    assert pathlib.Path(out).stat().st_size == 900
    assert {loc["thumb_size"] for loc in sent} == {"s"}


def test_message_download_passes_quality_and_thumb_through():
    calls = []

    class FakeClient:
        async def download_media(self, *args, **kwargs):
            calls.append((args, kwargs))
            return "out.jpg"

    msg = Message.from_tl({"_": "message", "id": 5, "message": "",
                           "peer_id": {"_": "peerUser", "user_id": 9}})
    msg._client = FakeClient()
    assert run(msg.download("out.jpg", quality=720, thumb="m")) == "out.jpg"
    _, kwargs = calls[0]
    assert kwargs["quality"] == 720 and kwargs["thumb"] == "m"


def test_download_media_object_saves_a_thumbnail(sent, tmp_path):
    media = {"_": "messageMediaDocument", "document": dict(FILE["document"], dc_id=2)}
    out = run(make_client(700)._download_media_object(media, str(tmp_path / "t.jpg"), thumb="lowest"))
    assert pathlib.Path(out).stat().st_size == 700
    assert {loc["thumb_size"] for loc in sent} == {"s"}


def test_download_media_forwards_quality_and_thumb(sent, tmp_path):
    media = {"_": "messageMediaDocument", "document": dict(FILE["document"], dc_id=2)}
    client = make_client(3000)

    class Found:
        raw = {"media": media}

    async def get_message(peer, msg_id):
        return Found()

    client.get_message = get_message
    out = run(client.download_media("me", 5, str(tmp_path / "m.jpg"), thumb="m"))
    assert pathlib.Path(out).stat().st_size == 3000
    assert {loc["thumb_size"] for loc in sent} == {"m"}

    with pytest.raises(ValueError, match="no thumbnail"):
        run(client.download_media("me", 5, str(tmp_path / "x.jpg"), thumb="z"))
    assert not (tmp_path / "x.jpg").exists()
