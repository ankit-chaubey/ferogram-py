from __future__ import annotations

import asyncio
import os

import pytest
import support

support.install()

from test_regressions import _download, _expected  # noqa: E402

from ferogram.client import Client  # noqa: E402
from ferogram.methods.media._progress import run_with_progress  # noqa: E402
from ferogram.methods.media.locate import media_location  # noqa: E402
from ferogram.transfer import TransferHandle  # noqa: E402
from ferogram.types import Message, ParseMode  # noqa: E402


def test_small_download_takes_the_sequential_path():
    path, _, error = _download(100_000)
    assert error is None
    with open(path, "rb") as fh:
        assert fh.read() == _expected(100_000)


def test_sequential_download_detects_truncation_and_cleans_up():
    path, _, error = _download(100_000, short={0})
    assert isinstance(error, RuntimeError) and "expected" in str(error)
    assert not os.path.exists(path) and not os.path.exists(path + ".part")


def test_media_location_for_photo_and_document():
    photo = {"_": "messageMediaPhoto", "photo": {
        "id": 1, "access_hash": 2, "file_reference": b"r", "dc_id": 4,
        "sizes": [{"type": "m", "size": 10}, {"type": "y", "size": 99}]}}
    loc, size, dc = media_location(photo, "original", 2)
    assert loc["_"] == "inputPhotoFileLocation" and loc["thumb_size"] == "y"
    assert (size, dc) == (99, 4)
    doc = {"_": "messageMediaDocument", "document": {"id": 5, "access_hash": 6, "size": 7}}
    loc, size, dc = media_location(doc, "original", 2)
    assert loc["_"] == "inputDocumentFileLocation" and (size, dc) == (7, 2)
    with pytest.raises(ValueError, match="Unsupported"):
        media_location({"_": "messageMediaGeo"}, "original", 2)


def test_progress_wrapper_reports_final_state_and_passes_handle():
    seen = []

    async def call(handle):
        handle._set_total(10)
        handle._add_bytes(10)
        return "done"

    out = asyncio.run(run_with_progress(call, lambda d, t: seen.append((d, t)), None))
    assert out == "done" and seen == [(10, 10)]

    async def passthrough(handle):
        return handle

    given = TransferHandle()
    assert asyncio.run(run_with_progress(passthrough, None, given)) is given
    assert asyncio.run(run_with_progress(passthrough, None, None)) is None


def test_parse_text_modes():
    c = Client(api_id=1, api_hash="x" * 32)
    assert c._parse_text("*a*", None) == ("*a*", [])
    plain, ents = c._parse_text("**a**", "md")
    assert plain == "a" and ents
    plain, ents = c._parse_text("<b>a</b>", ParseMode.HTML)
    assert plain == "a" and ents


def test_message_download_delegates_to_the_client():
    calls = []

    class C:
        async def download_media(self, *args, **kw):
            calls.append((args, kw))
            return "/tmp/x"

    m = Message.from_tl({"_": "message", "id": 7, "peer_id": {"_": "peerUser", "user_id": 3}})
    m._client = C()
    assert asyncio.run(m.download("/tmp/x", quality="highest")) == "/tmp/x"
    assert calls[0][0] == (3, 7, "/tmp/x") and calls[0][1]["quality"] == "highest"
