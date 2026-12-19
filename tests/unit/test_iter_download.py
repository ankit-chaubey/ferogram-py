# iter_download: ranges, chunking, DC handling and early stop. A fake connection
# serves slices of an in-memory file and records every request.

from __future__ import annotations

import asyncio
import contextlib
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
types = importlib.import_module("ferogram.types")

CONTENT = bytes(i % 251 for i in range(600_000))
CHUNK = 256 * 1024


def run(coro):
    return asyncio.run(coro)


class FakeConn:
    def __init__(self, content=CONTENT, errors=()):
        self.content = content
        self.errors = list(errors)
        self.requests = []

    async def rpc_call(self, request: bytes) -> bytes:
        offset, limit = struct.unpack("<qi", request[-12:])
        self.requests.append((offset, limit))
        if self.errors:
            raise RuntimeError(self.errors.pop(0))
        data = self.content[offset:offset + limit]
        return tl.serialize({"_": "upload.file", "type": {"_": "storage.fileUnknown"}, "mtime": 0, "bytes": data},
                            schema._SCHEMA)


def make_client(home=None, other=None):
    c = Client.__new__(Client)
    c._log = logging.getLogger("ferogram-test")
    c._dc_id = 2
    c.home = home or FakeConn()
    c.other = other or FakeConn()
    c.slots = []

    @contextlib.asynccontextmanager
    async def worker_slot(dc_id=None):
        c.slots.append(dc_id)
        yield c.other

    async def open_worker_conn(dc_id):
        c.slots.append(("opened", dc_id))
        return c.other

    c._require_conn = lambda: c.home
    c._worker_slot = worker_slot
    c._open_worker_conn = open_worker_conn
    return c


def media(size=len(CONTENT), dc_id=2):
    return {"_": "messageMediaDocument", "document": {
        "_": "document", "id": 1, "access_hash": 2, "file_reference": b"r", "dc_id": dc_id,
        "size": size, "mime_type": "application/octet-stream", "date": 1, "attributes": [],
    }}


def collect(c, file, **kw):
    async def go():
        return [chunk async for chunk in c.iter_download(file, **kw)]
    return run(go())


def test_streams_the_whole_file_in_order():
    c = make_client()
    chunks = collect(c, media())
    assert b"".join(chunks) == CONTENT
    assert [len(x) for x in chunks] == [CHUNK, CHUNK, len(CONTENT) - 2 * CHUNK]
    assert c.home.requests == [(0, CHUNK), (CHUNK, CHUNK), (2 * CHUNK, CHUNK)]
    assert c.slots == []


def test_a_range_is_cut_at_both_ends_and_needs_one_request():
    c = make_client()
    assert b"".join(collect(c, media(), offset=300_000, limit=1000)) == CONTENT[300_000:301_000]
    assert c.home.requests == [(CHUNK, CHUNK)]


def test_a_range_across_chunks():
    c = make_client()
    assert b"".join(collect(c, media(), offset=100, limit=300_000)) == CONTENT[100:300_100]
    assert [r[0] for r in c.home.requests] == [0, CHUNK]


def test_offset_without_limit_reads_to_the_end():
    c = make_client()
    assert b"".join(collect(c, media(), offset=500_000)) == CONTENT[500_000:]


def test_a_range_past_the_end_makes_no_request():
    c = make_client()
    assert collect(c, media(), offset=len(CONTENT)) == []
    assert collect(c, media(), offset=10, limit=0) == []
    assert c.home.requests == []


def test_limit_beyond_the_end_is_clamped():
    c = make_client()
    assert b"".join(collect(c, media(), offset=590_000, limit=10_000_000)) == CONTENT[590_000:]


def test_small_chunks_stay_aligned():
    c = make_client()
    got = collect(c, media(), offset=5000, limit=9000, chunk_size=4096)
    assert b"".join(got) == CONTENT[5000:14000]
    assert all(off % 4096 == 0 for off, _ in c.home.requests)


def test_unknown_size_reads_until_a_short_chunk():
    c = make_client()
    assert b"".join(collect(c, media(size=0))) == CONTENT


def test_a_file_on_another_dc_uses_a_worker_connection():
    c = make_client()
    assert b"".join(collect(c, media(dc_id=4))) == CONTENT
    assert c.slots == [4] and c.home.requests == [] and len(c.other.requests) == 3


def test_flood_wait_is_waited_out(monkeypatch):
    slept = []

    async def fake_sleep(seconds):
        slept.append(seconds)

    c = make_client(home=FakeConn(errors=["rpc error 420: FLOOD_WAIT_3 (value: 3)"]))
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    assert b"".join(collect(c, media())) == CONTENT
    assert slept == [3.5]


def test_file_migrate_switches_connection():
    c = make_client(home=FakeConn(errors=["rpc error 303: FILE_MIGRATE (4)"]))
    assert b"".join(collect(c, media())) == CONTENT
    assert ("opened", 4) in c.slots


def test_other_errors_propagate():
    c = make_client(home=FakeConn(errors=["rpc error 400: FILE_REFERENCE_EXPIRED"]))
    with pytest.raises(RuntimeError, match="FILE_REFERENCE_EXPIRED"):
        collect(c, media())


def test_stopping_early_stops_the_download():
    c = make_client()

    async def go():
        async for chunk in c.iter_download(media()):
            return chunk

    assert run(go()) == CONTENT[:CHUNK]
    assert len(c.home.requests) <= 2


def test_accepts_messages_photos_and_documents():
    c = make_client()
    msg = types.Message.from_tl({"_": "message", "id": 1, "peer_id": {"_": "peerUser", "user_id": 3},
                                 "date": 1, "message": "", "media": media()})
    assert b"".join(collect(c, msg)) == CONTENT
    assert isinstance(msg.media, types.Document)
    assert b"".join(collect(c, msg.media)) == CONTENT
    photo_media = {"_": "messageMediaPhoto", "photo": {
        "_": "photo", "id": 1, "access_hash": 2, "file_reference": b"r", "date": 1, "dc_id": 2,
        "sizes": [{"_": "photoSize", "type": "y", "w": 1, "h": 1, "size": len(CONTENT)}],
    }}
    with_photo = types.Message.from_tl({"_": "message", "id": 3, "peer_id": {"_": "peerUser", "user_id": 3},
                                        "date": 1, "message": "", "media": photo_media})
    assert isinstance(with_photo.media, types.Photo)
    assert b"".join(collect(c, with_photo.media)) == CONTENT
    with pytest.raises(ValueError, match="no media"):
        collect(c, types.Message.from_tl({"_": "message", "id": 2, "peer_id": {"_": "peerUser", "user_id": 3},
                                          "date": 1, "message": ""}))
    with pytest.raises(TypeError, match="cannot download str"):
        collect(c, "path")


@pytest.mark.parametrize("kw,match", [
    ({"chunk_size": 1000}, "chunk_size"),
    ({"chunk_size": 1024 * 1024}, "chunk_size"),
    ({"chunk_size": 3 * 4096}, "chunk_size"),
    ({"offset": -1}, "negative"),
    ({"limit": -1}, "negative"),
    ({"quality": "best"}, "quality"),
])
def test_bad_arguments(kw, match):
    c = make_client()
    with pytest.raises(ValueError, match=match):
        collect(c, media(), **kw)
