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

"""Wire primitives."""

from __future__ import annotations

import struct


class TLDecodeError(ValueError):
    pass


class TLEncodeError(ValueError):
    pass


def _u16(s: str) -> int:
    if s.isascii():
        return len(s)
    return len(s.encode("utf-16-le")) // 2


_S_u32 = struct.Struct("<I")


_pack_u32_raw = _S_u32.pack


_pack_int32 = struct.Struct("<i").pack


_pack_int64 = struct.Struct("<q").pack


_pack_double = struct.Struct("<d").pack


_TRUE_B = b"\xb5\x75\x72\x99"


_FALSE_B = b"\x37\x97\x79\xbc"


_PAD = (b"", b"\x00\x00\x00", b"\x00\x00", b"\x00")


def _pack_uint32(v: int) -> bytes:
    return _pack_u32_raw(v & 0xFFFFFFFF)


def _pack_bool(v: bool) -> bytes:
    return _TRUE_B if v else _FALSE_B


def _pack_string(s: str) -> bytes:
    return _pack_bytes(s.encode() if isinstance(s, str) else bytes(s))


def _pack_bytes(b: bytes) -> bytes:
    n = len(b)
    if n <= 253:
        return bytes((n,)) + b + _PAD[(n + 1) & 3]
    if n >= 1 << 24:
        raise TLEncodeError(f"bytes value of {n} bytes exceeds the 16 MiB TL limit")
    return bytes((254, n & 255, (n >> 8) & 255, n >> 16)) + b + _PAD[n & 3]
