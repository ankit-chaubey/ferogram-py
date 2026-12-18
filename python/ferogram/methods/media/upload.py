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

"""Uploading files."""

from __future__ import annotations

import asyncio
import hashlib
import os
from collections import deque
from contextlib import AsyncExitStack
from typing import Any, Callable

from ..._ferogram import DcConnection
from ..._wire import _rand_i64
from ...raw import tl as _tl
from ...raw.generated._tl_schema import _SCHEMA, _SCHEMA_BY_CID
from ...transfer import (
    TransferHandle,
)
from ...types import Peer
from ._progress import run_with_progress


class UploadMethods:
    """Uploading files."""
    async def upload_file(self, path: str, *, on_progress: "Callable[[int, int], None] | None" = None,
                          handle: "TransferHandle | None" = None) -> dict:
        """Upload a file and return the inputFile dict.

        `on_progress(bytes_done, total_bytes)` is called once per second and
        once more at the end. Pass a TransferHandle to pause, resume or cancel.
        """
        return await run_with_progress(lambda h: self._upload_file(path, h), on_progress, handle)

    async def _upload_file(self, path: str, handle: "TransferHandle | None" = None) -> dict:
        """Upload a file using independent parallel worker connections.

        Each worker opens its own authorized DcConnection (see
        `_open_worker_conn`) so concurrent parts genuinely pipeline on
        separate sockets instead of all contending for one connection's
        internal lock the way a single shared connection would. Part sizes
        and worker counts match ferogram's Rust core. Supports pause,
        resume, and cancel via a TransferHandle. Small files (<10 MB) use a
        single worker; large files use up to 4 concurrent workers.

        Note: unlike ferogram's Rust `upload_file_concurrent`, a FILE_MIGRATE
        mid-upload is not handled here -- it would require redirecting every
        worker to the new DC in lockstep, which adds real complexity for an
        edge case that's rare on `upload.saveFilePart`/`saveBigFilePart`. If
        you hit it in practice, open an issue and we can add it.

        Returns an inputFile or inputFileBig dict ready to pass to sendMedia.
        """
        BIG_THRESHOLD = 10 * 1024 * 1024

        if not os.path.isfile(path):
            raise FileNotFoundError(f"No such file: {path!r}")

        file_name = os.path.basename(path)
        file_size = os.path.getsize(path)
        is_big    = file_size >= BIG_THRESHOLD
        part_size, total_parts = self._upload_part_size(file_size)
        n_workers  = max(1, min(self._upload_worker_count(file_size), total_parts))
        file_id    = _rand_i64()
        md5        = hashlib.md5() if not is_big else None

        if handle is not None:
            handle._set_total(file_size)
            handle._reset_start()

        # Read all chunks up front into a slot list so workers can index directly.
        # For very large files this would be memory-heavy; in that case the Rust
        # side streams from disk. Here we chunk lazily but hold references so
        # parallel workers can re-read on retry without reopening the file.
        chunks: list[bytes] = []
        with open(path, "rb") as fh:
            while True:
                chunk = fh.read(part_size)
                if not chunk:
                    break
                chunks.append(chunk)
                if md5 is not None:
                    md5.update(chunk)

        # Open independent worker connections (sequentially -- see
        # _open_worker_conn for why), each holding a `max_tcp_connections`
        # permit for the life of this upload. Falls back to the home
        # connection alone if no extra workers could be opened at all.
        conns: list[DcConnection] = []
        stack = AsyncExitStack()
        for _ in range(n_workers):
            try:
                conns.append(await stack.enter_async_context(self._worker_slot(self._dc_id)))
            except Exception as e:
                self._log.warning(
                    "upload_file: worker connection failed, continuing with %d worker(s): %s",
                    max(len(conns), 1), e,
                )
                break
        # Each conn above is a dedicated socket opened just for this
        # transfer  - safe to consume into a PipelinedSender. The fallback
        # below reuses the client's shared session connection instead, which
        # must keep working for everything else the client does, so it can
        # never be handed off to into_pipelined_sender().
        dedicated = bool(conns)
        if not conns:
            conns = [self._require_conn()]

        next_part = 0
        next_part_lock = asyncio.Lock()

        async def upload_part_on(conn: "DcConnection", part_idx: int, chunk: bytes) -> None:
            MAX_ATTEMPTS = 5
            delay = 1.0
            for attempt in range(MAX_ATTEMPTS):
                if handle is not None:
                    await handle._poll_pause_cancel()
                try:
                    if is_big:
                        req = {
                            "_": "upload.saveBigFilePart",
                            "file_id": file_id,
                            "file_part": part_idx,
                            "file_total_parts": total_parts,
                            "bytes": chunk,
                        }
                    else:
                        req = {
                            "_": "upload.saveFilePart",
                            "file_id": file_id,
                            "file_part": part_idx,
                            "bytes": chunk,
                        }
                    req_bytes  = _tl.serialize(req, _SCHEMA)
                    resp_bytes = await conn.rpc_call(req_bytes)
                    ok = _tl.deserialize(resp_bytes, _SCHEMA_BY_CID)
                    if not ok:
                        raise RuntimeError(f"upload_file: part {part_idx} rejected by server")
                    if handle is not None:
                        handle._add_bytes(len(chunk))
                    return
                except Exception as e:
                    if attempt == MAX_ATTEMPTS - 1:
                        raise
                    self._log.warning(
                        "upload_file: part %d failed (attempt %d/%d): %s, retrying in %.1fs",
                        part_idx, attempt + 1, MAX_ATTEMPTS, e, delay,
                    )
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, 30.0)

        def _build_upload_req(part_idx: int, chunk: bytes) -> bytes:
            if is_big:
                req = {
                    "_": "upload.saveBigFilePart",
                    "file_id": file_id,
                    "file_part": part_idx,
                    "file_total_parts": total_parts,
                    "bytes": chunk,
                }
            else:
                req = {
                    "_": "upload.saveFilePart",
                    "file_id": file_id,
                    "file_part": part_idx,
                    "bytes": chunk,
                }
            return _tl.serialize(req, _SCHEMA)

        async def worker(conn: "DcConnection") -> None:
            nonlocal next_part
            while True:
                async with next_part_lock:
                    if next_part >= total_parts:
                        return
                    idx = next_part
                    next_part += 1
                await upload_part_on(conn, idx, chunks[idx])

        async def worker_pipelined(conn: "DcConnection") -> None:
            """X > 1 worker: keeps `upload_pipeline_depth` chunk requests in
            flight on one socket at once instead of one-at-a-time. Mirrors
            the sliding-window loop in ferogram's Rust `media.rs`."""
            nonlocal next_part
            depth = max(1, self._transfer_limits.upload_pipeline_depth)
            sender = await conn.into_pipelined_sender()
            # Sliding window of (part_idx, chunk, in-flight PipelinedRequest).
            window: deque[tuple[int, bytes, Any]] = deque()

            async def submit_next() -> bool:
                nonlocal next_part
                async with next_part_lock:
                    if next_part >= total_parts:
                        return False
                    idx = next_part
                    next_part += 1
                chunk = chunks[idx]
                request = await sender.enqueue(_build_upload_req(idx, chunk))
                window.append((idx, chunk, request))
                return True

            while True:
                if handle is not None:
                    await handle._poll_pause_cancel()
                while len(window) < depth:
                    if not await submit_next():
                        break
                if not window:
                    return
                idx, chunk, request = window.popleft()
                try:
                    resp_bytes = await request.wait()
                except Exception as e:
                    if not sender.is_alive():
                        raise
                    # Transient failure on an otherwise-live connection:
                    # retry this one part directly, out of band from the
                    # window, rather than tearing down the whole worker.
                    self._log.warning(
                        "upload_file: pipelined part %d failed, retrying directly: %s",
                        idx, e,
                    )
                    resp_bytes = await sender.call(_build_upload_req(idx, chunk))
                ok = _tl.deserialize(resp_bytes, _SCHEMA_BY_CID)
                if not ok:
                    raise RuntimeError(f"upload_file: part {idx} rejected by server")
                if handle is not None:
                    handle._add_bytes(len(chunk))

        try:
            if dedicated:
                await asyncio.gather(*[worker_pipelined(c) for c in conns])
            else:
                await asyncio.gather(*[worker(c) for c in conns])
        finally:
            await stack.aclose()

        if is_big:
            return {"_": "inputFileBig", "id": file_id, "parts": total_parts, "name": file_name}
        return {
            "_": "inputFile",
            "id": file_id,
            "parts": total_parts,
            "name": file_name,
            "md5_checksum": md5.hexdigest() if md5 else "",  # type: ignore[union-attr]
        }

    async def upload_media(self, peer: Peer, path: str) -> int | None:
        """Send a local file to a chat as a document and return the ID of the sent message.

        `send_document()` does the same and returns the whole `Message`, so prefer it.
        """
        result = await self.send_document(peer, path)
        msg = result.get("updates", [{}])[0] if isinstance(result.get("updates"), list) else {}
        return msg.get("id")
