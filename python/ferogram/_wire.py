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

"""Wire constants, packers and request builders."""

from __future__ import annotations

import random
import struct
from typing import Callable

_Handler = tuple[Callable, list[Callable]]


_DEVICE_MODEL    = "Python"


_SYSTEM_VERSION  = "1.0"


_APP_VERSION     = "1.0"


_LANG_CODE       = "en"


_SYSTEM_LANG     = "en"


_LANG_PACK       = ""


# invokeWithLayer / initConnection / help.getConfig constructor IDs (not in api.tl schema)
_CID_INVOKE_WITH_LAYER     = 0xda9b0d0d


_CID_INIT_CONNECTION       = 0xc1cd5ea9


_CID_HELP_GET_CONFIG       = 0xc4f9186b


_CID_IMPORT_AUTHORIZATION  = 0xa57a7dad


_getrandbits = random.getrandbits


def _rand_i64() -> int:
    x = _getrandbits(64)
    return x - (1 << 64) if x >> 63 else x


def _pack_u32(v: int) -> bytes: return struct.pack("<I", v & 0xFFFFFFFF)


def _pack_i32(v: int) -> bytes: return struct.pack("<i", v)


def _pack_i64(v: int) -> bytes: return struct.pack("<q", v)


def _pack_str(s: str)  -> bytes:
    b = s.encode()
    n = len(b)
    if n <= 253:
        header = bytes([n])
        pad = (4 - (n + 1) % 4) % 4
    else:
        header = bytes([254, n & 0xFF, (n >> 8) & 0xFF, (n >> 16) & 0xFF])
        pad = (4 - n % 4) % 4
    return header + b + b"\x00" * pad


def _pack_bytes(b: bytes) -> bytes:
    # TL "bytes" uses the same length-prefixed/padded wire format as "string".
    n = len(b)
    if n <= 253:
        header = bytes([n])
        pad = (4 - (n + 1) % 4) % 4
    else:
        header = bytes([254, n & 0xFF, (n >> 8) & 0xFF, (n >> 16) & 0xFF])
        pad = (4 - n % 4) % 4
    return header + b + b"\x00" * pad


def _build_init_connection(api_id: int, device: str, sys_ver: str, app_ver: str,
                            sys_lang: str, lang_pack: str, lang_code: str,
                            inner_bytes: bytes) -> bytes:
    # initConnection#c1cd5ea9 flags:# api_id:int device_model:string system_version:string
    #   app_version:string system_lang_code:string lang_pack:string lang_code:string
    #   proxy:flags.0?... params:flags.1?... query:!X
    flags = 0  # no proxy, no params
    return (
        _pack_u32(_CID_INIT_CONNECTION)
        + _pack_u32(flags)
        + _pack_i32(api_id)
        + _pack_str(device)
        + _pack_str(sys_ver)
        + _pack_str(app_ver)
        + _pack_str(sys_lang)
        + _pack_str(lang_pack)
        + _pack_str(lang_code)
        + inner_bytes
    )


def _build_invoke_with_layer(layer: int, inner_bytes: bytes) -> bytes:
    return _pack_u32(_CID_INVOKE_WITH_LAYER) + _pack_i32(layer) + inner_bytes


def _build_help_get_config() -> bytes:
    return _pack_u32(_CID_HELP_GET_CONFIG)


def _build_import_authorization(id_: int, bytes_: bytes) -> bytes:
    # auth.importAuthorization#a57a7dad id:long bytes:bytes = auth.Authorization
    return _pack_u32(_CID_IMPORT_AUTHORIZATION) + _pack_i64(id_) + _pack_bytes(bytes_)
