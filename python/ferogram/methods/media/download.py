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
from typing import Callable

from ..._internal import _parse_migrate
from ...raw import tl as _tl
from ...raw.generated._tl_schema import _SCHEMA, _SCHEMA_BY_CID
from ...transfer import TransferHandle
from ...types import Peer
from ._flood import _MAX_FLOOD_SLEEP, _parse_flood_wait
from ._progress import run_with_progress


class DownloadMethods:
    async def download_media(self, peer: Peer, msg_id: int, path: str, *,
                             on_progress: "Callable[[int, int], None] | None" = None,
                             handle: "TransferHandle | None" = None,
                             quality: str = "original") -> str:
        """Download media from a message to a local file and return the path.

        Uses parallel worker connections opened on the DC the media lives on,
        with chunk sizes matching ferogram's Rust download. `on_progress(done,
        total)` is called once per second and once at the end. Pass a
        TransferHandle to pause, resume or cancel.

        `quality` picks a variant from the media's `alt_documents`: one of
        `"original"` (default), `"highest"` or `"lowest"`. Media with no
        alternates always uses `"original"`. Use `available_qualities()` to see
        what is on offer.
        """
        return await run_with_progress(
            lambda h: self._download_message_media(peer, msg_id, path, h, quality),
            on_progress, handle,
        )

    async def _download_message_media(self, peer: Peer, msg_id: int, path: str,
                                      handle: "TransferHandle | None", quality: str) -> str:
        msg = await self.get_message(peer, msg_id)
        if not msg:
            raise ValueError(f"Message {msg_id} not found")
        media = msg.raw.get("media", {})
        return await self._download_media_object(media, path, handle=handle, quality=quality)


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
