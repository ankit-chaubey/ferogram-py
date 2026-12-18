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

import os

from ...._internal import _parse_migrate
from .keys import CdnKeys
from .session import CdnSession
from .util import CHUNK, MAX_REFRESH, CdnError, Sink, with_flood
from ....raw import tl as _tl
from ....raw.generated._tl_schema import _SCHEMA, _SCHEMA_BY_CID


class CdnDownloadImpl(CdnKeys):
    async def _main_call(self, conn, obj):
        req = _tl.serialize(obj, _SCHEMA)
        return _tl.deserialize(await with_flood(lambda: conn.rpc_call(req)), _SCHEMA_BY_CID)

    async def _download_file_cdn(self, out_path, location, dc_id, size, handle):
        conn = self._require_conn() if dc_id == self._dc_id else await self._open_worker_conn(dc_id)
        offset = refreshes = 0
        with open(out_path, "wb") as fh:
            sink = Sink(fh, handle)
            while True:
                if handle is not None:
                    await handle._poll_pause_cancel()
                get = {
                    "_": "upload.getFile",
                    "cdn_supported": True,
                    "location": location,
                    "offset": offset,
                    "limit": CHUNK,
                }
                try:
                    res = await self._main_call(conn, get)
                except RuntimeError as e:
                    dc = _parse_migrate(str(e))
                    if dc is None:
                        raise
                    conn = await self._open_worker_conn(dc)
                    continue
                if res.get("_") == "upload.fileCdnRedirect":
                    refreshes += 1
                    if refreshes > MAX_REFRESH + 1:
                        raise CdnError("CDN token kept expiring")
                    nxt = await CdnSession(self, conn, res, sink, size, handle).run(offset)
                    if nxt is None:
                        break
                    offset = nxt
                    continue
                data = bytes(res.get("bytes", b""))
                if not data:
                    break
                sink.put(offset, data)
                offset += len(data)
                if len(data) < CHUNK or (size > 0 and offset >= size):
                    break
        got = os.path.getsize(out_path)
        if size > 0 and got != size:
            raise CdnError(f"download ended at {got} bytes, expected {size}")
