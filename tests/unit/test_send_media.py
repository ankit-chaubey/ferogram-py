# send_file and the media shortcuts: what ends up in the request for each kind of
# input. A fake transport records every request and checks it against the schema.

from __future__ import annotations

import asyncio
import importlib
import io
import logging
import os
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import support  # noqa: E402

support.install()

tl = importlib.import_module("ferogram.raw.tl")
SCHEMA = importlib.import_module("ferogram.raw.generated._tl_schema")._SCHEMA
Client = importlib.import_module("ferogram.client").Client
types = importlib.import_module("ferogram.types")

PEER = {"_": "inputPeerUser", "user_id": 3, "access_hash": 4}
JPEG = b"\xff\xd8\xff\xe0" + b"\0" * 60
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 60
MP4 = b"\0\0\0\x18ftypmp42" + b"\0" * 50


def run(coro):
    return asyncio.run(coro)


def make_client(album_ids=(11, 12, 13)):
    c = Client.__new__(Client)
    c.parse_mode = None
    c._log = logging.getLogger("ferogram-test")
    c.calls = []
    c.uploads = []

    async def rpc(obj, **_kw):
        tl.serialize(obj, SCHEMA)
        c.calls.append(obj)
        kind = obj["_"]
        if kind == "messages.uploadMedia":
            n = len(c.calls)
            return {"_": "messageMediaPhoto", "photo": {"_": "photo", "id": n, "access_hash": n * 10, "file_reference": b"r"}}
        if kind == "messages.sendMultiMedia":
            return {"_": "updates", "updates": [
                {"_": "updateNewMessage", "message": {"_": "message", "id": i, "peer_id": {"_": "peerUser", "user_id": 3},
                                                       "date": 1, "message": ""}}
                for i in reversed(album_ids)
            ]}
        return {"_": "updateShortSentMessage", "id": 7, "date": 1, "out": True}

    async def resolve_peer(_peer):
        return PEER

    async def upload_file(path, **kw):
        c.uploads.append((path, os.path.exists(path), kw))
        return {"_": "inputFile", "id": 1, "parts": 1, "name": os.path.basename(path), "md5_checksum": ""}

    c._rpc = rpc
    c._resolve_peer = resolve_peer
    c.upload_file = upload_file
    c._populate_cache = lambda r: None
    return c


@pytest.fixture
def jpeg(tmp_path):
    p = tmp_path / "pic.jpg"
    p.write_bytes(JPEG)
    return str(p)


def message(msg_id=1, media=None):
    msg = types.Message.from_tl({"_": "message", "id": msg_id, "peer_id": {"_": "peerUser", "user_id": 3},
                                 "date": 1, "message": ""})
    msg.media = media
    return msg


def last(c):
    return c.calls[-1]


def test_jpeg_path_goes_out_as_a_photo(jpeg):
    c = make_client()
    msg = run(c.send_file("x", jpeg, "hello"))
    req = last(c)
    assert req["_"] == "messages.sendMedia" and req["message"] == "hello"
    assert req["media"]["_"] == "inputMediaUploadedPhoto"
    assert msg.id == 7


def test_force_document_keeps_the_file_uncompressed(jpeg):
    c = make_client()
    run(c.send_file("x", jpeg, force_document=True))
    media = last(c)["media"]
    assert media["_"] == "inputMediaUploadedDocument" and media["force_file"] is True
    assert media["mime_type"] == "image/jpeg"
    assert {"_": "documentAttributeFilename", "file_name": "pic.jpg"} in media["attributes"]


def test_bytes_are_spooled_to_a_temp_file_and_removed():
    c = make_client()
    run(c.send_file("x", PNG, file_name="logo.png"))
    path, existed, _ = c.uploads[0]
    assert existed and path.endswith(".png")
    assert not os.path.exists(path)
    assert last(c)["media"]["_"] == "inputMediaUploadedPhoto"


def test_binary_file_object_uses_its_name():
    c = make_client()
    f = io.BytesIO(MP4)
    f.name = "/some/dir/clip.mp4"
    run(c.send_file("x", f))
    media = last(c)["media"]
    assert media["mime_type"] == "video/mp4"
    assert {"_": "documentAttributeFilename", "file_name": "clip.mp4"} in media["attributes"]


def test_text_file_objects_are_rejected():
    c = make_client()
    with pytest.raises(TypeError, match="binary"):
        run(c.send_file("x", io.StringIO("nope")))


def test_missing_path_raises_file_not_found():
    c = make_client()
    with pytest.raises(FileNotFoundError, match="nope.bin"):
        run(c.send_file("x", "/tmp/definitely/nope.bin"))


def test_unsupported_type_is_a_type_error():
    c = make_client()
    with pytest.raises(TypeError, match="cannot send int"):
        run(c.send_file("x", 12))


def test_urls_are_sent_without_uploading():
    c = make_client()
    run(c.send_file("x", "https://example.com/a/pic.png?x=1"))
    assert last(c)["media"] == {"_": "inputMediaPhotoExternal", "url": "https://example.com/a/pic.png?x=1"}
    run(c.send_file("x", "https://example.com/clip.mp4", spoiler=True, ttl=5))
    assert last(c)["media"] == {"_": "inputMediaDocumentExternal", "url": "https://example.com/clip.mp4",
                                "spoiler": True, "ttl_seconds": 5}
    assert c.uploads == []


def test_photo_and_document_objects_are_sent_again_by_reference():
    c = make_client()
    photo = types.Photo(id=1, access_hash=2, file_reference=b"ref")
    run(c.send_file("x", photo))
    assert last(c)["media"] == {"_": "inputMediaPhoto", "id": {
        "_": "inputPhoto", "id": 1, "access_hash": 2, "file_reference": b"ref"}}
    doc = types.Document(id=5, access_hash=6, file_reference=b"d", mime_type="text/plain")
    run(c.send_file("x", doc, spoiler=True))
    assert last(c)["media"]["_"] == "inputMediaDocument" and last(c)["media"]["spoiler"] is True
    assert c.uploads == []


def test_a_message_is_sent_again_by_its_media():
    c = make_client()
    doc = types.Document(id=5, access_hash=6, file_reference=b"d", mime_type="text/plain")
    msg = message(1, doc)
    run(c.send_file("x", msg))
    assert last(c)["media"]["id"]["id"] == 5
    with pytest.raises(ValueError, match="no photo or file"):
        run(c.send_file("x", message(2)))


def test_video_gets_a_video_attribute_and_streaming(tmp_path):
    p = tmp_path / "clip.bin"
    p.write_bytes(MP4)
    c = make_client()
    run(c.send_video("x", str(p), duration=3, width=640, height=360))
    media = last(c)["media"]
    video = [a for a in media["attributes"] if a["_"] == "documentAttributeVideo"][0]
    assert media["mime_type"] == "video/mp4"
    assert video["duration"] == 3.0 and video["w"] == 640 and video["h"] == 360 and video["supports_streaming"]


def test_send_video_fixes_an_unknown_mime_type():
    c = make_client()
    run(c.send_video("x", b"not really a video", file_name="x.dat"))
    assert last(c)["media"]["mime_type"] == "video/mp4"


def test_voice_note_and_round_video_flags():
    c = make_client()
    run(c.send_file("x", b"abc", file_name="a.ogg", voice_note=True, duration=4))
    audio = [a for a in last(c)["media"]["attributes"] if a["_"] == "documentAttributeAudio"][0]
    assert audio == {"_": "documentAttributeAudio", "voice": True, "duration": 4}
    run(c.send_file("x", MP4, file_name="r.mp4", video_note=True))
    video = [a for a in last(c)["media"]["attributes"] if a["_"] == "documentAttributeVideo"][0]
    assert video["round_message"] is True and video["w"] == 240


def test_gif_is_sent_as_an_animation():
    c = make_client()
    run(c.send_file("x", b"GIF89a" + b"\0" * 40, file_name="fun.gif"))
    media = last(c)["media"]
    kinds = [a["_"] for a in media["attributes"]]
    assert "documentAttributeAnimated" in kinds and "documentAttributeVideo" not in kinds


def test_shortcuts_force_their_kind(tmp_path):
    p = tmp_path / "pic.webp"
    p.write_bytes(b"RIFF\0\0\0\0WEBP" + b"\0" * 40)
    c = make_client()
    run(c.send_photo("x", str(p)))
    assert last(c)["media"]["_"] == "inputMediaUploadedPhoto"
    run(c.send_document("x", str(p), "cap", "image/webp"))
    assert last(c)["media"]["force_file"] is True
    run(c.send_sticker("x", str(p)))
    assert "force_file" not in last(c)["media"]


def test_shortcuts_reject_unknown_keywords(jpeg):
    c = make_client()
    with pytest.raises(TypeError, match="bogus"):
        run(c.send_photo("x", jpeg, bogus=1))


def test_audio_title_and_performer_are_kept():
    c = make_client()
    run(c.send_audio("x", b"ID3" + b"\0" * 40, file_name="s.mp3", title="T", performer="P", duration=9))
    audio = [a for a in last(c)["media"]["attributes"] if a["_"] == "documentAttributeAudio"][0]
    assert audio["title"] == "T" and audio["performer"] == "P" and audio["duration"] == 9


def test_user_attributes_replace_generated_ones():
    c = make_client()
    mine = {"_": "documentAttributeVideo", "duration": 1.0, "w": 10, "h": 20}
    run(c.send_file("x", MP4, file_name="a.mp4", attributes=[mine]))
    videos = [a for a in last(c)["media"]["attributes"] if a["_"] == "documentAttributeVideo"]
    assert videos == [mine]


def test_thumb_is_uploaded(jpeg):
    c = make_client()
    run(c.send_file("x", b"data", file_name="a.bin", thumb=jpeg))
    assert len(c.uploads) == 2
    assert last(c)["media"]["thumb"]["_"] == "inputFile"


def test_send_options_reach_the_request(jpeg):
    c = make_client()
    msg = message(42)
    run(c.send_file("x", jpeg, reply_to=msg, silent=True, noforwards=True, schedule_date=99,
                    reply_markup={"_": "replyKeyboardHide"}))
    req = last(c)
    assert req["reply_to"] == {"_": "inputReplyToMessage", "reply_to_msg_id": 42}
    assert req["silent"] and req["noforwards"] and req["schedule_date"] == 99
    assert req["reply_markup"] == {"_": "replyKeyboardHide"}


def test_caption_is_parsed():
    c = make_client()
    run(c.send_file("x", JPEG, "<b>hi</b>", parse_mode="html", file_name="a.jpg"))
    req = last(c)
    assert req["message"] == "hi" and req["entities"][0]["_"] == "messageEntityBold"


def test_progress_options_reach_upload_file(jpeg):
    c = make_client()
    cb = lambda done, total: None  # noqa: E731
    run(c.send_file("x", jpeg, on_progress=cb))
    assert c.uploads[0][2]["on_progress"] is cb


def test_message_reply_file_quotes_the_message(jpeg):
    c = make_client()
    msg = message(42)
    msg._client = c
    run(msg.reply_file(jpeg, "cap"))
    assert last(c)["reply_to"]["reply_to_msg_id"] == 42


def test_album_uploads_then_sends_one_request(jpeg):
    c = make_client()
    out = run(c.send_file("x", [jpeg, jpeg, jpeg], "first caption"))
    kinds = [x["_"] for x in c.calls]
    assert kinds == ["messages.uploadMedia"] * 3 + ["messages.sendMultiMedia"]
    items = last(c)["multi_media"]
    assert [i["message"] for i in items] == ["first caption", "", ""]
    assert items[0]["media"]["_"] == "inputMediaPhoto"
    assert [m.id for m in out] == [11, 12, 13]


def test_album_takes_one_caption_per_file(jpeg):
    c = make_client()
    run(c.send_file("x", [jpeg, jpeg], ["a", "b"]))
    assert [i["message"] for i in last(c)["multi_media"]] == ["a", "b"]


def test_album_can_mix_files_and_references():
    c = make_client()
    photo = types.Photo(id=1, access_hash=2, file_reference=b"r")
    run(c.send_file("x", [photo, "https://example.com/a.jpg"]))
    kinds = [x["_"] for x in c.calls]
    assert kinds == ["messages.uploadMedia", "messages.sendMultiMedia"]


def test_album_limits_and_markup(jpeg):
    c = make_client()
    with pytest.raises(ValueError, match="1 to 10"):
        run(c.send_file("x", []))
    with pytest.raises(ValueError, match="1 to 10"):
        run(c.send_file("x", [jpeg] * 11))
    with pytest.raises(ValueError, match="reply_markup"):
        run(c.send_file("x", [jpeg, jpeg], reply_markup={"_": "replyKeyboardHide"}))


def test_album_of_one_is_a_plain_send_that_returns_a_list(jpeg):
    c = make_client()
    out = run(c.send_file("x", [jpeg]))
    assert last(c)["_"] == "messages.sendMedia" and isinstance(out, list) and len(out) == 1


def test_send_location_kinds():
    c = make_client()
    run(c.send_location("x", 1.5, 2.5))
    assert last(c)["media"] == {"_": "inputMediaGeoPoint", "geo_point": {"_": "inputGeoPoint", "lat": 1.5, "long": 2.5}}
    run(c.send_location("x", 1, 2, title="Cafe", address="Main St"))
    assert last(c)["media"]["_"] == "inputMediaVenue" and last(c)["media"]["title"] == "Cafe"
    run(c.send_location("x", 1, 2, live_period=600, heading=90, proximity_radius=50, accuracy=10))
    media = last(c)["media"]
    assert media["_"] == "inputMediaGeoLive" and media["period"] == 600 and media["heading"] == 90
    assert media["geo_point"]["accuracy_radius"] == 10
    with pytest.raises(ValueError, match="live"):
        run(c.send_location("x", 1, 2, live_period=600, title="no"))


def test_send_contact():
    c = make_client()
    run(c.send_contact("x", "+15551234", "Ann", "Lee", reply_to=5, silent=True))
    req = last(c)
    assert req["media"] == {"_": "inputMediaContact", "phone_number": "+15551234", "first_name": "Ann",
                            "last_name": "Lee", "vcard": ""}
    assert req["reply_to"]["reply_to_msg_id"] == 5 and req["silent"] is True
