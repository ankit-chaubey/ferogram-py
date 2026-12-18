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

import hashlib

from .util import CdnError


def add_hashes(table, hashes):
    for h in hashes or []:
        table[int(h["offset"])] = (int(h["limit"]), bytes(h["hash"]))


def verify_parts(table, offset, requested, data):
    end = offset + len(data)
    short = len(data) < requested
    pos = offset
    while pos < end:
        entry = table.get(pos)
        if entry is None:
            return pos
        limit, expected = entry
        if limit <= 0:
            raise CdnError(f"hash part at {pos} has length {limit}")
        stop = pos + limit
        if stop > end:
            if not short:
                raise CdnError(f"chunk at {offset} cuts the hash part at {pos}")
            stop = end
        if hashlib.sha256(data[pos - offset:stop - offset]).digest() != expected:
            raise CdnError(f"hash mismatch at offset {pos}")
        pos = stop
    return None
