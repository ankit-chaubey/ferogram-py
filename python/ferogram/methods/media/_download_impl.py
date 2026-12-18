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

"""Parallel and pipelined download of one media object."""

from __future__ import annotations

import asyncio
import os
from collections import deque
from contextlib import AsyncExitStack, suppress
from typing import Any

from ..._ferogram import DcConnection
from ..._internal import _parse_migrate
from ...raw import tl as _tl
from ...raw.generated._tl_schema import _SCHEMA, _SCHEMA_BY_CID
from ...transfer import (
    TransferHandle,
)
from ._flood import _MAX_FLOOD_HITS, _MAX_FLOOD_SLEEP, _parse_flood_wait
from .locate import media_location


class DownloadImpl:
    async def _download_media_object(self, media: dict, path: str, *,
                                      handle: "TransferHandle | None" = None,
                                      quality: str = "original", cdn: bool = False) -> str:
        if not isinstance(media, dict):
            raise ValueError("No media in message")
        if quality not in ("original", "highest", "lowest"):
            raise ValueError(
                f'unknown quality {quality!r}, use: "original" | "highest" | "lowest"'
            )
        location, file_size, media_dc_id = media_location(media, quality, self._dc_id)

        chunk_size = self._download_chunk_size(file_size)
        n_workers  = self._download_worker_count(file_size)
        total_parts = max(1, (file_size + chunk_size - 1) // chunk_size) if file_size > 0 else None

        if handle is not None:
            handle._set_total(file_size)
            handle._reset_start()

        async def open_conn_for(dc_id: int) -> "DcConnection":
            if dc_id == self._dc_id:
                return self._require_conn()
            return await self._open_worker_conn(dc_id)

        out_path = path + ".part"
        try:
            if cdn:
                await self._download_file_cdn(out_path, location, media_dc_id, file_size, handle)
            elif total_parts is not None and total_parts > 1 and n_workers > 1:
                n_workers = min(n_workers, total_parts)

                # Open independent worker connections directly on the DC the
                # media lives on (sequentially -- see _open_worker_conn), each
                # holding a `max_tcp_connections` permit for the life of this
                # download.
                conns: list[DcConnection] = []
                dl_stack = AsyncExitStack()
                for _ in range(n_workers):
                    try:
                        conns.append(await dl_stack.enter_async_context(self._worker_slot(media_dc_id)))
                    except Exception as e:
                        self._log.warning(
                            "download: worker connection to DC%d failed, continuing with %d worker(s): %s",
                            media_dc_id, max(len(conns), 1), e,
                        )
                        break
                # Same reasoning as upload_file: only conns opened here are
                # dedicated sockets safe to hand off to a PipelinedSender. The
                # fallback reuses the shared home connection and must stay on
                # the one-at-a-time path.
                dl_dedicated = bool(conns)
                if not conns:
                    conns = [await open_conn_for(media_dc_id)]

                fh = open(out_path, "wb")

                def expected_len(idx: int) -> int:
                    return chunk_size if idx < total_parts - 1 else file_size - idx * chunk_size

                def store_part(idx: int, data: bytes) -> None:
                    if len(data) != expected_len(idx):
                        raise RuntimeError(
                            f"download part {idx}: received {len(data)} bytes, expected {expected_len(idx)}"
                        )
                    fh.seek(idx * chunk_size)
                    fh.write(data)

                next_part = 0
                next_part_lock = asyncio.Lock()

                async def fetch_part_on(conn: "DcConnection", part_idx: int) -> "DcConnection":
                    offset = part_idx * chunk_size
                    MAX_ATTEMPTS = 5
                    delay = 1.0
                    attempt = 0
                    while True:
                        if handle is not None:
                            await handle._poll_pause_cancel()
                        try:
                            req_bytes = _tl.serialize({
                                "_": "upload.getFile",
                                "location": location,
                                "offset": offset,
                                "limit": chunk_size,
                            }, _SCHEMA)
                            resp_bytes = await conn.rpc_call(req_bytes)
                            result = _tl.deserialize(resp_bytes, _SCHEMA_BY_CID)
                            data = result.get("bytes", b"") if isinstance(result, dict) else b""
                            store_part(part_idx, data)
                            if handle is not None:
                                handle._add_bytes(len(data))
                            return conn
                        except Exception as e:
                            flood = _parse_flood_wait(str(e)) if isinstance(e, RuntimeError) else None
                            if flood is not None and flood <= _MAX_FLOOD_SLEEP:
                                self._log.warning(
                                    "download: FLOOD_WAIT_%d on part %d, sleeping", flood, part_idx,
                                )
                                await asyncio.sleep(flood + 0.5)
                                continue  # flood waits don't consume a retry attempt
                            new_dc = _parse_migrate(str(e)) if isinstance(e, RuntimeError) else None
                            if new_dc is not None:
                                self._log.info(
                                    "download: FILE_MIGRATE_%d for part %d, reopening worker on new DC",
                                    new_dc, part_idx,
                                )
                                conn = await self._open_worker_conn(new_dc)
                                continue  # migrate redirects don't consume a retry attempt
                            attempt += 1
                            if attempt >= MAX_ATTEMPTS:
                                raise
                            self._log.warning(
                                "download: part %d failed (attempt %d/%d): %s, retrying in %.1fs",
                                part_idx, attempt, MAX_ATTEMPTS, e, delay,
                            )
                            await asyncio.sleep(delay)
                            delay = min(delay * 2, 30.0)

                async def worker(conn: "DcConnection") -> None:
                    nonlocal next_part
                    cur_conn = conn
                    while True:
                        async with next_part_lock:
                            if next_part >= total_parts:
                                return
                            idx = next_part
                            next_part += 1
                        cur_conn = await fetch_part_on(cur_conn, idx)

                def _build_download_req(offset: int) -> bytes:
                    return _tl.serialize({
                        "_": "upload.getFile",
                        "location": location,
                        "offset": offset,
                        "limit": chunk_size,
                    }, _SCHEMA)

                async def worker_pipelined(conn: "DcConnection") -> None:
                    """X > 1 worker: keeps `download_pipeline_depth` chunk
                    requests in flight on one socket at once. Mirrors the
                    sliding-window loop in ferogram's Rust `media.rs`."""
                    nonlocal next_part
                    flood_hits = 0
                    depth = max(1, self._transfer_limits.download_pipeline_depth)
                    sender = await conn.into_pipelined_sender()
                    # Sliding window of (part_idx, in-flight PipelinedRequest).
                    window: deque[tuple[int, Any]] = deque()

                    async def submit_next() -> bool:
                        nonlocal next_part
                        async with next_part_lock:
                            if next_part >= total_parts:
                                return False
                            idx = next_part
                            next_part += 1
                        request = await sender.enqueue(_build_download_req(idx * chunk_size))
                        window.append((idx, request))
                        return True

                    while True:
                        if handle is not None:
                            await handle._poll_pause_cancel()
                        while len(window) < depth:
                            if not await submit_next():
                                break
                        if not window:
                            return
                        idx, request = window.popleft()
                        try:
                            resp_bytes = await request.wait()
                        except Exception as e:
                            flood = _parse_flood_wait(str(e)) if isinstance(e, RuntimeError) else None
                            if flood is not None:
                                flood_hits += 1
                                if flood > _MAX_FLOOD_SLEEP or flood_hits > _MAX_FLOOD_HITS:
                                    raise
                                # Every request still in flight was throttled too:
                                # wait once, then resubmit the whole window.
                                self._log.warning(
                                    "download: FLOOD_WAIT_%d on part %d, sleeping then resubmitting %d part(s)",
                                    flood, idx, 1 + len(window),
                                )
                                pending = [idx] + [w[0] for w in window]
                                window.clear()
                                await asyncio.sleep(flood + 0.5)
                                for pidx in sorted(pending):
                                    window.append((pidx, await sender.enqueue(_build_download_req(pidx * chunk_size))))
                                continue
                            new_dc = _parse_migrate(str(e)) if isinstance(e, RuntimeError) else None
                            if new_dc is not None:
                                # A redirect invalidates every part still in
                                # flight from the old DC/session, not just this
                                # one -- reopen fresh and resubmit the lot.
                                self._log.info(
                                    "download: FILE_MIGRATE_%d mid-pipeline, reopening on new DC (part %d)",
                                    new_dc, idx,
                                )
                                pending = [idx] + [w[0] for w in window]
                                window.clear()
                                new_conn = await self._open_worker_conn(new_dc)
                                sender = await new_conn.into_pipelined_sender()
                                for pidx in sorted(pending):
                                    req = await sender.enqueue(_build_download_req(pidx * chunk_size))
                                    window.append((pidx, req))
                                continue
                            if not sender.is_alive():
                                raise
                            self._log.warning(
                                "download: pipelined part %d failed, retrying directly: %s",
                                idx, e,
                            )
                            resp_bytes = await sender.call(_build_download_req(idx * chunk_size))
                        result = _tl.deserialize(resp_bytes, _SCHEMA_BY_CID)
                        data = result.get("bytes", b"") if isinstance(result, dict) else b""
                        if len(data) != expected_len(idx):
                            resp_bytes = await sender.call(_build_download_req(idx * chunk_size))
                            result = _tl.deserialize(resp_bytes, _SCHEMA_BY_CID)
                            data = result.get("bytes", b"") if isinstance(result, dict) else b""
                        store_part(idx, data)
                        flood_hits = 0
                        if handle is not None:
                            handle._add_bytes(len(data))

                try:
                    if dl_dedicated:
                        await asyncio.gather(*[worker_pipelined(c) for c in conns])
                    else:
                        await asyncio.gather(*[worker(c) for c in conns])
                finally:
                    await dl_stack.aclose()
                    fh.close()
            else:
                await self._download_sequential(
                    out_path, location, media_dc_id, chunk_size, file_size, handle,
                )

            os.replace(out_path, path)
        except BaseException:
            with suppress(OSError):
                os.remove(out_path)
            raise

        return path
