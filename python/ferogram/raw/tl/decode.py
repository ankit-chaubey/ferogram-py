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

"""Object deserialization."""

from __future__ import annotations

import struct
from typing import Any

from .classes import _flag_markers, _load_class
from .coerce import _BOOL_FALSE, _BOOL_TRUE, _VECTOR_CID
from .wire import TLDecodeError


def deserialize(data: bytes, schema_by_cid: dict) -> Any:
    rd = _CID_READERS.get(_u32(data, 0)[0]) if len(data) >= 4 else None
    if rd is not None:
        try:
            return rd(data, 4)[0]
        except TLDecodeError:
            raise
        except (struct.error, IndexError) as e:
            raise TLDecodeError(f"truncated or malformed TL data: {e}") from e
    if len(data) >= 4:
        cid = struct.unpack_from("<I", data, 0)[0]
        if cid not in (_BOOL_TRUE, _BOOL_FALSE, _VECTOR_CID) and cid not in schema_by_cid:
            return {"_cid": hex(cid), "_raw": bytes(data[4:])}
    try:
        return _read_object(data, 0, schema_by_cid)[0]
    except TLDecodeError:
        raise
    except (struct.error, IndexError) as e:
        raise TLDecodeError(f"truncated or malformed TL data: {e}") from e


def _check_count(count: int, data: bytes, pos: int) -> None:
    if count * 4 > len(data) - pos:
        raise TLDecodeError(f"vector of {count} items overruns buffer at offset {pos}")


# CID -> generated class; populated lazily on first deserialize call.
_CID_TO_CLASS: dict[int, type] | None = None


def _ensure_cid_map() -> dict[int, type]:
    global _CID_TO_CLASS
    if _CID_TO_CLASS is None:
        from ..generated._tl_schema import _SCHEMA_BY_CID
        mapping: dict[int, type] = {}
        for cid, (name, _fields) in _SCHEMA_BY_CID.items():
            cls = _load_class(name)
            if cls is not None:
                mapping[cid] = cls
                if cid not in (_BOOL_TRUE, _BOOL_FALSE, _VECTOR_CID):
                    _CID_READERS[cid] = cls.from_bytes
        _CID_TO_CLASS = mapping
    return _CID_TO_CLASS


_u32 = struct.Struct("<I").unpack_from


_i32 = struct.Struct("<i").unpack_from


_i64 = struct.Struct("<q").unpack_from


_f64 = struct.Struct("<d").unpack_from


_CID_READERS: dict[int, Any] = {}


def _read_object(data: bytes, pos: int, schema_by_cid: dict) -> tuple[Any, int]:
    cid = _u32(data, pos)[0]
    new_pos = pos + 4

    rd = _CID_READERS.get(cid)
    if rd is not None:
        return rd(data, new_pos)

    if cid == _BOOL_TRUE:
        return True, new_pos
    if cid == _BOOL_FALSE:
        return False, new_pos

    if cid == _VECTOR_CID:
        count = _u32(data, new_pos)[0]
        item_pos = new_pos + 4
        _check_count(count, data, item_pos)
        items = []
        for _ in range(count):
            item, item_pos = _read_object(data, item_pos, schema_by_cid)
            items.append(item)
        return items, item_pos

    entry = schema_by_cid.get(cid)
    if entry is not None:
        cls = _load_class(entry[0])
        if cls is not None:
            rd = _CID_READERS[cid] = cls.from_bytes
            return rd(data, new_pos)

    return _read_value(data, pos, schema_by_cid)


def _read_uint32(data: bytes, pos: int) -> tuple[int, int]:
    return _u32(data, pos)[0], pos + 4


def _read_int32(data: bytes, pos: int) -> tuple[int, int]:
    return _i32(data, pos)[0], pos + 4


def _read_int64(data: bytes, pos: int) -> tuple[int, int]:
    return _i64(data, pos)[0], pos + 8


def _read_double(data: bytes, pos: int) -> tuple[float, int]:
    return _f64(data, pos)[0], pos + 8


def _read_bool(data: bytes, pos: int) -> tuple[bool, int]:
    return _u32(data, pos)[0] == _BOOL_TRUE, pos + 4


def _read_string(data: bytes, pos: int) -> tuple[str, int]:
    b, pos = _read_bytes(data, pos)
    return b.decode("utf-8", "replace"), pos


def _read_int128(data: bytes, pos: int) -> tuple[int, int]:
    return int.from_bytes(data[pos:pos + 16], "little"), pos + 16


def _read_int256(data: bytes, pos: int) -> tuple[int, int]:
    return int.from_bytes(data[pos:pos + 32], "little"), pos + 32


def _read_bytes(data: bytes, pos: int) -> tuple[bytes, int]:
    if pos >= len(data):
        raise TLDecodeError(f"bytes field starts past end of buffer at offset {pos}")
    first = data[pos]
    if first <= 253:
        n = first
        start = pos + 1
        pad = (4 - (n + 1) % 4) % 4
    else:
        if pos + 4 > len(data):
            raise TLDecodeError(f"bytes header overruns buffer at offset {pos}")
        n = data[pos+1] | (data[pos+2] << 8) | (data[pos+3] << 16)
        start = pos + 4
        pad = (4 - n % 4) % 4
    end = start + n
    if end > len(data):
        raise TLDecodeError(f"bytes field of {n} bytes overruns buffer at offset {pos}")
    return data[start:end], end + pad


def _read_value(data: bytes, pos: int, schema: dict) -> tuple[Any, int]:
    cid, pos = _read_uint32(data, pos)

    if cid == _BOOL_TRUE:  return True,  pos
    if cid == _BOOL_FALSE: return False, pos

    if cid == _VECTOR_CID:
        count, pos = _read_uint32(data, pos)
        _check_count(count, data, pos)
        items = []
        for _ in range(count):
            item, pos = _read_object(data, pos, schema)
            items.append(item)
        return items, pos

    if cid not in schema:
        raise TLDecodeError(f"unknown constructor {hex(cid)} at offset {pos - 4}")

    name, fields = schema[cid]
    obj: dict[str, Any] = {"_": name}

    # Every flag group's word (including "flags" itself) is read lazily,
    # on first encounter of a field that's actually gated on it. Do NOT
    # special-case "flags" as always-first: some constructors declare a
    # field before the "flags:#" marker in the schema text (e.g.
    # poll#966e2dbf and wallPaper#a437c3ed both read "id" before flags),
    # and hoisting the word early would misread that field's bytes as
    # the flags word.
    flag_words: dict[str, int] = {}
    at: dict[int, list[str]] = {}
    for group, idx in _flag_markers(name).items():
        at.setdefault(idx, []).append(group)

    for i, (fname, ftype, flag) in enumerate(fields):
        for group in at.get(i, ()):
            flag_words[group], pos = _read_uint32(data, pos)
        if flag is not None:
            group, bit = flag
            if group not in flag_words:
                flag_words[group], pos = _read_uint32(data, pos)
            if not (flag_words[group] & (1 << bit)):
                continue
            if ftype in ("true", "True"):
                obj[fname] = True
                continue
            val, pos = _read_typed(data, pos, ftype, schema)
            obj[fname] = val
            continue

        if ftype in ("true", "True"):
            obj[fname] = True
            continue
        val, pos = _read_typed(data, pos, ftype, schema)
        obj[fname] = val
    for group in at.get(len(fields), ()):
        flag_words[group], pos = _read_uint32(data, pos)

    return obj, pos


_TYPED_READERS = {
    "int": _read_int32,
    "long": _read_int64,
    "double": _read_double,
    "string": _read_string,
    "bytes": _read_bytes,
    "Bool": _read_bool,
    "int128": _read_int128,
    "int256": _read_int256,
}


def _read_vector(data: bytes, pos: int, inner: str, schema: dict) -> tuple[list, int]:
    count = _u32(data, pos + 4)[0]
    pos += 8
    _check_count(count, data, pos)
    if inner == "int":
        return list(struct.unpack_from(f"<{count}i", data, pos)), pos + 4 * count
    if inner == "long":
        return list(struct.unpack_from(f"<{count}q", data, pos)), pos + 8 * count
    items = []
    rd = _TYPED_READERS.get(inner)
    if rd is not None:
        for _ in range(count):
            item, pos = rd(data, pos)
            items.append(item)
    elif inner.startswith(("Vector<", "vector<")):
        sub = inner[7:-1]
        for _ in range(count):
            item, pos = _read_vector(data, pos, sub, schema)
            items.append(item)
    else:
        for _ in range(count):
            item, pos = _read_object(data, pos, schema)
            items.append(item)
    return items, pos


def _read_typed(data: bytes, pos: int, ftype: str, schema: dict) -> tuple[Any, int]:
    rd = _TYPED_READERS.get(ftype)
    if rd is not None:
        return rd(data, pos)
    if ftype.startswith(("Vector<", "vector<")):
        return _read_vector(data, pos, ftype[7:-1], schema)
    return _read_object(data, pos, schema)
