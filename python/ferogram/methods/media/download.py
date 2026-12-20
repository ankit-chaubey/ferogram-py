# Copyright (c) Ankit Chaubey <ankitchaubey.dev@gmail.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
#
# ferogram is a high-performance Telegram MTProto framework written in Rust.
# ferogram-py is a Python MTProto library powered by ferogram, delivering
# native Rust performance through a clean and Pythonic API for building
# Telegram clients, bots, and applications.
#
# Rust: https://github.com/ankit-chaubey/ferogram
# Python: https://github.com/ankit-chaubey/ferogram-py
#
# If you use or modify this code, keep this notice at the top of the file
# and include the LICENSE-MIT or LICENSE-APACHE file from this repository.

"""Downloading media."""

from __future__ import annotations

import asyncio
from contextlib import AsyncExitStack
from typing import Any, AsyncIterator, Callable

from ..._internal import _parse_migrate
from ...raw import tl as _tl
from ...raw.generated._tl_schema import _SCHEMA, _SCHEMA_BY_CID
from ...transfer import TransferHandle
from ...types import Document, Message, Peer, Photo
from ._flood import _MAX_FLOOD_SLEEP, _parse_flood_wait
from ._progress import run_with_progress
from .locate import media_location

# Telegram only serves chunks that start at a multiple of the chunk size, so the
# size has to divide 1 MiB. 512 KiB is the largest the connection reads safely.
_MAX_CHUNK = 512 * 1024


def _media_dict(file: Any) -> dict:
    """The `messageMedia...` dict behind a Message, Photo or Document."""
    if isinstance(file, dict):
        return file
    if isinstance(file, Message):
        media = file.raw.get("media")
        if not isinstance(media, dict):
            raise ValueError("this message has no media")
        return media
    if isinstance(file, Photo):
        return {"_": "messageMediaPhoto", "photo": file.raw}
    if isinstance(file, Document):
        return {"_": "messageMediaDocument", "document": file.raw}
    raise TypeError(f"cannot download {type(file).__name__}: pass a Message, Photo or Document")


class DownloadMethods:
    """Downloading media from messages."""
    async def download_media(self, peer: Peer, msg_id: int, path: str, *,
                             on_progress: "Callable[[int, int], None] | None" = None,
                             handle: "TransferHandle | None" = None,
                             quality: "str | int" = "original",
                             thumb: "bool | str | None" = None, cdn: bool = False) -> str:
        """Download media from a message to a local file and return the path.

        Uses parallel worker connections opened on the DC the media lives on,
        with chunk sizes matching ferogram's Rust download. `on_progress(done,
        total)` is called once per second and once at the end. Pass a
        TransferHandle to pause, resume or cancel.

        `quality` chooses which version to download:

        - `"original"` (default): the file as sent. For a photo this is the
          largest size.
        - `"highest"` and `"lowest"`: the best or lightest version.
        - A video height such as `720` or `"720p"`: the tallest variant that is
          not taller than that, or the smallest one if all are taller.
        - A photo size letter such as `"m"` or `"x"`: that exact size.

        Videos have several versions only when Telegram transcoded them, and a
        photo always has several sizes. Plain files have one, so `quality` does
        nothing for them. `available_qualities()` lists what a message offers.

        `thumb` downloads a thumbnail of a file, video or audio instead of the
        file itself: `True` or `"highest"` for the largest, `"lowest"`, or a
        letter such as `"m"`. `available_thumbs()` lists them. A photo has no
        thumbnails of its own, ask for a smaller size with `quality` instead.
        Raises `ValueError` if the requested version doesn't exist.

        `cdn=True` opts in to Telegram's CDN: the file is requested with
        `cdn_supported`, and if Telegram redirects to a CDN DC the parts are
        fetched there, decrypted and checked against their SHA-256 hashes.
        If Telegram does not redirect, the file comes from the main DC as
        usual. CDN downloads are sequential, one connection, so they are
        slower than the default parallel path on files that are not
        redirected. Default is `False`.
        """
        return await run_with_progress(
            lambda h: self._download_message_media(peer, msg_id, path, h, quality, cdn, thumb),
            on_progress, handle,
        )

    async def download_profile_photo(self, peer: Peer, path: str, *, big: bool = True,
                                     on_progress: "Callable[[int, int], None] | None" = None,
                                     handle: "TransferHandle | None" = None) -> "str | None":
        """Download the current profile photo of a user, group or channel and return the path.

        Returns None when the peer has no photo, or Telegram doesn't show it to this
        account. `big=True` (default) is the full-size photo and `big=False` the small
        version clients use as an avatar. `on_progress` and `handle` work as in
        `download_media()`. To get a past profile photo, take it from
        `get_chat_photos()` and pass it to `iter_download()`.
        """
        entity = await self.get_entity(peer)
        photo = getattr(entity, "raw", {}).get("photo") if entity is not None else None
        if not isinstance(photo, dict) or not photo.get("photo_id"):
            return None
        media = {
            "_": "profilePhoto",
            "peer": await self._resolve_peer(peer),
            "photo_id": photo["photo_id"],
            "dc_id": photo.get("dc_id") or self._dc_id,
            "big": big,
        }
        return await run_with_progress(
            lambda h: self._download_media_object(media, path, handle=h), on_progress, handle,
        )

    async def iter_download(self, file: Any, *, offset: int = 0, limit: int | None = None,
                            chunk_size: int | None = None, quality: "str | int" = "original",
                            thumb: "bool | str | None" = None) -> AsyncIterator[bytes]:
        """Stream a file from Telegram as `bytes` chunks, without writing it to disk::

            async for chunk in app.iter_download(message):
                out.write(chunk)

        `file` is a `Message` with media, a `Photo` or a `Document`. The chunks come
        in order and the next one is already on its way while you handle the current
        one. Stopping the loop early stops the download.

        `offset` is the byte to start at and `limit` the number of bytes to read, so
        you can fetch one range of a large file, for example to serve an HTTP range
        request. The first chunk is cut at `offset` and the last at `limit`.
        `chunk_size` must be a multiple of 4096 that divides 1048576 and is at most
        524288, and defaults to what `download_media()` uses. `quality` and `thumb` work as in
        `download_media()`.

        This uses one connection, so `download_media()` is faster for saving a whole
        file.
        """
        if offset < 0 or (limit is not None and limit < 0):
            raise ValueError("offset and limit cannot be negative")
        location, file_size, dc_id = media_location(_media_dict(file), quality, self._dc_id, thumb)
        size = chunk_size or self._download_chunk_size(file_size)
        if size % 4096 or size > _MAX_CHUNK or (1 << 20) % size:
            raise ValueError("chunk_size must be a multiple of 4096 that divides 1048576 and is at most 524288")
        end = None if limit is None else offset + limit
        if file_size > 0:
            end = file_size if end is None else min(end, file_size)
        if end is not None and offset >= end:
            return

        async with AsyncExitStack() as stack:
            if dc_id == self._dc_id:
                conn = self._require_conn()
            else:
                conn = await stack.enter_async_context(self._worker_slot(dc_id))

            async def fetch(at: int) -> bytes:
                nonlocal conn
                migrations = 0
                while True:
                    request = _tl.serialize(
                        {"_": "upload.getFile", "location": location, "offset": at, "limit": size}, _SCHEMA,
                    )
                    try:
                        response = await conn.rpc_call(request)
                    except RuntimeError as e:
                        flood = _parse_flood_wait(str(e))
                        if flood is not None and flood <= _MAX_FLOOD_SLEEP:
                            await asyncio.sleep(flood + 0.5)
                            continue
                        new_dc = _parse_migrate(str(e))
                        if new_dc is not None and migrations < 3:
                            migrations += 1
                            conn = await self._open_worker_conn(new_dc)
                            continue
                        raise
                    result = _tl.deserialize(response, _SCHEMA_BY_CID)
                    if not isinstance(result, dict):
                        return b""
                    if result.get("_") == "upload.fileCdnRedirect":
                        raise RuntimeError("Telegram moved this file to a CDN, use download_media(cdn=True)")
                    return result.get("bytes", b"")

            position = offset - offset % size
            pending = asyncio.ensure_future(fetch(position))
            try:
                while True:
                    data = await pending
                    pending = None
                    following = position + size
                    last = len(data) < size or (end is not None and following >= end)
                    if not last:
                        pending = asyncio.ensure_future(fetch(following))
                    start = max(offset - position, 0)
                    stop = len(data) if end is None else min(len(data), end - position)
                    if stop > start:
                        yield data[start:stop]
                    if last:
                        return
                    position = following
            finally:
                if pending is not None:
                    pending.cancel()
                    await asyncio.gather(pending, return_exceptions=True)

    async def _download_message_media(self, peer: Peer, msg_id: int, path: str,
                                      handle: "TransferHandle | None", quality: "str | int",
                                      cdn: bool = False, thumb: "bool | str | None" = None) -> str:
        msg = await self.get_message(peer, msg_id)
        if not msg:
            raise ValueError(f"Message {msg_id} not found")
        media = msg.raw.get("media", {})
        return await self._download_media_object(media, path, handle=handle, quality=quality, cdn=cdn,
                                                 thumb=thumb)


    async def _download_sequential(self, out_path: str, location: dict, dc_id: int,
                                   chunk_size: int, file_size: int,
                                   handle: "TransferHandle | None") -> None:
        # Sequential path: unknown size or single worker. Uses the
        # media's actual DC, not the home connection.
        conn = self._require_conn() if dc_id == self._dc_id else await self._open_worker_conn(dc_id)
        offset = 0
        with open(out_path, "wb") as fh:
            while True:
                if handle is not None:
                    await handle._poll_pause_cancel()
                req_bytes = _tl.serialize({
                    "_": "upload.getFile",
                    "location": location,
                    "offset": offset,
                    "limit": chunk_size,
                }, _SCHEMA)
                try:
                    resp_bytes = await conn.rpc_call(req_bytes)
                except RuntimeError as e:
                    flood = _parse_flood_wait(str(e))
                    if flood is not None and flood <= _MAX_FLOOD_SLEEP:
                        await asyncio.sleep(flood + 0.5)
                        continue
                    new_dc = _parse_migrate(str(e))
                    if new_dc is not None:
                        conn = await self._open_worker_conn(new_dc)
                        continue
                    raise
                result = _tl.deserialize(resp_bytes, _SCHEMA_BY_CID)
                data = result.get("bytes", b"") if isinstance(result, dict) else b""
                if not data:
                    break
                fh.write(data)
                if handle is not None:
                    handle._add_bytes(len(data))
                offset += len(data)
                if len(data) < chunk_size:
                    break
        if file_size > 0 and offset != file_size:
            raise RuntimeError(f"download ended at {offset} bytes, expected {file_size}")
