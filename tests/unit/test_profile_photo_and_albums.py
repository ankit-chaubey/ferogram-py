# download_profile_photo and get_media_group.

from __future__ import annotations

import asyncio
import importlib
import logging
import pathlib
import struct
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import support  # noqa: E402

support.install()

tl = importlib.import_module("ferogram.raw.tl")
schema = importlib.import_module("ferogram.raw.generated._tl_schema")
Client = importlib.import_module("ferogram.client").Client
Message = importlib.import_module("ferogram.types").Message
TransferLimits = importlib.import_module("ferogram").TransferLimits
media_location = importlib.import_module("ferogram.methods.media.locate").media_location


def run(coro):
    return asyncio.run(coro)


class FakeConn:
    def __init__(self, size):
        self.content = bytes(i % 251 for i in range(size))

    async def rpc_call(self, request):
        offset, limit = struct.unpack("<qi", request[-12:])
        return tl.serialize({"_": "upload.file", "type": {"_": "storage.fileUnknown"}, "mtime": 0,
                             "bytes": self.content[offset:offset + limit]}, schema._SCHEMA)


PEER = {"_": "inputPeerUser", "user_id": 5, "access_hash": 8}


class Entity:
    def __init__(self, raw):
        self.raw = raw


def make_client(raw, size=300_000):
    c = Client.__new__(Client)
    c._log = logging.getLogger("ferogram-test")
    c._dc_id = 2
    c._transfer_limits = TransferLimits()
    c.opened = []
    home = FakeConn(size)
    c._require_conn = lambda: home

    async def open_worker_conn(dc_id):
        c.opened.append(dc_id)
        return FakeConn(size)

    async def get_entity(peer):
        return None if raw is None else Entity(raw)

    async def resolve_peer(peer):
        return PEER

    c._open_worker_conn = open_worker_conn
    c.get_entity = get_entity
    c._resolve_peer = resolve_peer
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


def test_media_location_for_a_profile_photo():
    media = {"_": "profilePhoto", "peer": PEER, "photo_id": 77, "dc_id": 4, "big": False}
    loc, size, dc = media_location(media, "original", 2)
    assert loc == {"_": "inputPeerPhotoFileLocation", "big": False, "peer": PEER, "photo_id": 77}
    assert (size, dc) == (0, 4)
    assert media_location({**media, "dc_id": 0}, "original", 2)[2] == 2


def test_a_profile_photo_takes_no_quality_or_thumb():
    media = {"_": "profilePhoto", "peer": PEER, "photo_id": 77, "dc_id": 2}
    with pytest.raises(ValueError, match="big=False"):
        media_location(media, "lowest", 2)
    with pytest.raises(ValueError, match="big=False"):
        media_location(media, "original", 2, thumb=True)


def test_download_profile_photo_saves_the_big_photo(sent, tmp_path):
    client = make_client({"photo": {"_": "userProfilePhoto", "photo_id": 77, "dc_id": 2}})
    out = run(client.download_profile_photo("@someone", str(tmp_path / "a.jpg")))
    assert pathlib.Path(out).stat().st_size == 300_000
    assert {(loc["_"], loc["big"], loc["photo_id"]) for loc in sent} == {("inputPeerPhotoFileLocation", True, 77)}
    assert all(loc["peer"] == PEER for loc in sent)


def test_download_profile_photo_small_variant(sent, tmp_path):
    client = make_client({"photo": {"photo_id": 12, "dc_id": 2}})
    run(client.download_profile_photo("@someone", str(tmp_path / "s.jpg"), big=False))
    assert {loc["big"] for loc in sent} == {False}


def test_download_profile_photo_goes_to_the_photos_data_center(sent, tmp_path):
    client = make_client({"photo": {"photo_id": 12, "dc_id": 4}}, size=1000)
    run(client.download_profile_photo("@someone", str(tmp_path / "d.jpg")))
    assert client.opened == [4]


@pytest.mark.parametrize("raw", [
    {}, {"photo": {"_": "userProfilePhotoEmpty"}}, {"photo": {"_": "chatPhotoEmpty"}}, {"photo": None}, None,
])
def test_download_profile_photo_returns_none_without_a_photo(sent, tmp_path, raw):
    client = make_client(raw)
    assert run(client.download_profile_photo("@someone", str(tmp_path / "n.jpg"))) is None
    assert not sent and not (tmp_path / "n.jpg").exists()


def test_download_profile_photo_reports_progress(sent, tmp_path):
    client = make_client({"photo": {"photo_id": 1, "dc_id": 2}}, size=50_000)
    seen = []
    run(client.download_profile_photo("me", str(tmp_path / "p.jpg"), on_progress=lambda d, t: seen.append(d)))
    assert seen and seen[-1] == 50_000


# ---- albums ----

def msg(i, grouped=None):
    d = {"_": "message", "id": i, "message": "", "peer_id": {"_": "peerUser", "user_id": 9}}
    if grouped is not None:
        d["grouped_id"] = grouped
    return Message.from_tl(d)


def album_client(messages):
    store = {m.id: m for m in messages}
    c = Client.__new__(Client)
    c.requested = []

    async def get_messages_by_id(peer, ids):
        c.requested.append(list(ids))
        return [store[i] for i in ids if i in store]

    c.get_messages_by_id = get_messages_by_id
    return c


def test_get_media_group_returns_the_whole_album_oldest_first():
    # an album in a private chat, with unrelated messages and another album around it
    msgs = [msg(100, 5), msg(101, 5), msg(103, 5), msg(104, 5), msg(102), msg(99, 4), msg(105, 6), msg(98)]
    group = run(album_client(msgs).get_media_group("me", 103))
    assert [m.id for m in group] == [100, 101, 103, 104]


def test_get_media_group_works_from_any_message_of_the_album():
    msgs = [msg(100, 5), msg(101, 5), msg(102, 5)]
    c = album_client(msgs)
    for i in (100, 101, 102):
        assert [m.id for m in run(c.get_media_group("me", i))] == [100, 101, 102]


def test_a_message_outside_an_album_comes_back_alone():
    c = album_client([msg(50), msg(51, 7)])
    group = run(c.get_media_group("me", 50))
    assert [m.id for m in group] == [50]
    assert len(c.requested) == 1


def test_a_missing_message_is_an_error():
    with pytest.raises(ValueError, match="Message 7 not found"):
        run(album_client([msg(50)]).get_media_group("me", 7))


def test_the_lookup_window_is_20_ids_each_side_and_never_below_1():
    c = album_client([msg(100, 5)])
    run(c.get_media_group("me", 100))
    assert c.requested[1] == list(range(80, 121))
    c = album_client([msg(3, 5), msg(4, 5)])
    run(c.get_media_group("me", 3))
    assert c.requested[1][0] == 1 and c.requested[1][-1] == 23


def test_message_get_media_group_uses_its_chat_and_id():
    calls = []

    class FakeClient:
        async def get_media_group(self, peer, msg_id):
            calls.append((peer, msg_id))
            return ["album"]

    m = msg(42, 5)
    m._client = FakeClient()
    assert run(m.get_media_group()) == ["album"]
    assert calls == [(9, 42)]
