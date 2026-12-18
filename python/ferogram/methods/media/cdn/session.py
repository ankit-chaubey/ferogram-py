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

from .... import _ferogram as native
from ...._wire import _build_init_connection, _build_invoke_with_layer
from ....raw import tl as _tl
from ....raw.generated._tl_schema import _SCHEMA, _SCHEMA_BY_CID, LAYER
from .hashes import add_hashes, verify_parts
from .util import CHUNK, MAX_TRIPS, CdnError, check_shape, not_inited, token_invalid, with_flood


class CdnSession:
    def __init__(self, client, main, redirect, sink, size, handle):
        self.c = client
        self.main = main
        self.sink = sink
        self.size = size
        self.handle = handle
        self.dc = int(redirect["dc_id"])
        self.token = bytes(redirect["file_token"])
        self.key = bytes(redirect["encryption_key"])
        self.iv = bytes(redirect["encryption_iv"])
        self.hashes = {}
        add_hashes(self.hashes, redirect.get("file_hashes"))
        self.conn = None
        self.inited = False

    async def open(self):
        pem = await self.c._cdn_pem(self.dc)
        addr = await self.c._cdn_addr(self.dc)
        self.conn = await native.CdnConnection.connect(addr, self.dc, pem, self.c.proxy)

    def wrap(self, inner):
        c = self.c
        api_id, _ = c._require_creds()
        init = _build_init_connection(
            api_id, "n/a", "n/a", c.app_version,
            c.system_lang_code, c.lang_pack, c.lang_code, inner,
        )
        return _build_invoke_with_layer(LAYER, init)

    async def send(self, inner):
        for retry in (True, False):
            try:
                out = await self.conn.rpc_call(inner if self.inited else self.wrap(inner))
            except RuntimeError as e:
                if retry and self.inited and not_inited(e):
                    self.inited = False
                    continue
                raise
            self.inited = True
            return out

    async def fetch(self, offset):
        check_shape(offset, CHUNK)
        req = _tl.serialize(
            {"_": "upload.getCdnFile", "file_token": self.token, "offset": offset, "limit": CHUNK},
            _SCHEMA,
        )
        res = _tl.deserialize(await with_flood(lambda: self.send(req)), _SCHEMA_BY_CID)
        kind = res.get("_")
        if kind == "upload.cdnFileReuploadNeeded":
            return {
                "_": "upload.reuploadCdnFile",
                "file_token": self.token,
                "request_token": bytes(res["request_token"]),
            }
        if kind != "upload.cdnFile":
            raise CdnError(f"unexpected answer {kind}")
        data = native.cdn_decrypt(bytes(res.get("bytes", b"")), self.key, self.iv, offset)
        missing = verify_parts(self.hashes, offset, CHUNK, data)
        if missing is None:
            return data
        return {"_": "upload.getCdnFileHashes", "file_token": self.token, "offset": missing}

    async def run(self, offset):
        await self.open()
        trips = 0
        while True:
            if self.handle is not None:
                await self.handle._poll_pause_cancel()
            try:
                step = await self.fetch(offset)
                if isinstance(step, dict):
                    trips += 1
                    if trips > MAX_TRIPS:
                        raise CdnError("too many main DC round trips")
                    add_hashes(self.hashes, await self.c._main_call(self.main, step))
                    continue
            except RuntimeError as e:
                if token_invalid(e):
                    return offset
                raise
            trips = 0
            if not step:
                return None
            self.sink.put(offset, step)
            offset += len(step)
            if len(step) < CHUNK or (self.size > 0 and offset >= self.size):
                return None
