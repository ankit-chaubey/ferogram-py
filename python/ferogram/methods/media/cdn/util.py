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

import asyncio

from .._flood import _MAX_FLOOD_HITS, _MAX_FLOOD_SLEEP, _parse_flood_wait

CHUNK = 128 * 1024
ALIGN = 4096
WINDOW = 1024 * 1024
MAX_TRIPS = 3
MAX_REFRESH = 3


class CdnError(RuntimeError):
    pass


def token_invalid(e):
    s = str(e)
    return "FILE_TOKEN_INVALID" in s or "REQUEST_TOKEN_INVALID" in s


def not_inited(e):
    s = str(e)
    return "CONNECTION_NOT_INITED" in s or "CONNECTION_LAYER_INVALID" in s


def check_shape(offset, limit):
    ok = (
        offset >= 0
        and offset % ALIGN == 0
        and 0 < limit <= WINDOW
        and limit % ALIGN == 0
        and WINDOW % limit == 0
        and offset % WINDOW + limit <= WINDOW
    )
    if not ok:
        raise CdnError(f"bad CDN request: offset={offset} limit={limit}")


async def with_flood(call):
    hits = 0
    while True:
        try:
            return await call()
        except RuntimeError as e:
            wait = _parse_flood_wait(str(e))
            hits += 1
            if wait is None or wait > _MAX_FLOOD_SLEEP or hits > _MAX_FLOOD_HITS:
                raise
            await asyncio.sleep(wait + 0.5)


class Sink:
    def __init__(self, fh, handle):
        self.fh = fh
        self.handle = handle

    def put(self, offset, data):
        self.fh.seek(offset)
        self.fh.write(data)
        if self.handle is not None:
            self.handle._add_bytes(len(data))
