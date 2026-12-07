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

"""Object serialization."""

from __future__ import annotations

import struct
from typing import Any

from .classes import _PY_KEYWORDS, _field_info, _flag_markers, _load_class
from .coerce import (
    _INT128_TYPES,
    _INT256_TYPES,
    _LONG_TYPES,
    _PEER_COERCE,
    _TRUE_TYPES,
    _VECTOR_HDR,
    _coerce_peer,
    _resolve,
)
from .wire import (
    TLEncodeError,
    _pack_bool,
    _pack_bytes,
    _pack_double,
    _pack_int32,
    _pack_int64,
    _pack_string,
    _pack_u32_raw,
    _pack_uint32,
)


def serialize(obj: Any, schema: dict) -> bytes:
    if type(obj) is dict:
        return serialize_object(obj, schema)
    if isinstance(obj, bool):
        return _pack_bool(obj)
    if isinstance(obj, int):
        if -(2**31) <= obj < 2**31:
            return _pack_int32(obj)
        return _pack_int64(obj)
    if isinstance(obj, float):
        return _pack_double(obj)
    if isinstance(obj, str):
        return _pack_string(obj)
    if isinstance(obj, bytes):
        return _pack_bytes(obj)
    if isinstance(obj, list):
        items = b"".join(serialize(i, schema) for i in obj)
        return _pack_uint32(0x1cb5c415) + _pack_uint32(len(obj)) + items
    if isinstance(obj, dict):
        return serialize_object(obj, schema)
    raise TypeError(f"cannot serialize {type(obj)}")


def _ser(v: Any, schema: dict) -> bytes:
    if type(v) is dict:
        return serialize_object(v, schema)
    if getattr(v, "_CID", None) is not None:
        return v.to_bytes()
    return serialize(_resolve(v), schema)


def _ser_peer(v: Any, ftype: str, schema: dict) -> bytes:
    if type(v) is dict:
        target = _PEER_COERCE[ftype].get(v.get("_"))
        if target is not None:
            v = {**v, "_": target}
        return serialize_object(v, schema)
    return _ser(_coerce_peer(v, ftype), schema)


class _CtorInfo:
    __slots__ = ("cid", "fields", "allowed", "required", "groups", "coerce", "renames", "cls")


_INFO: dict[str, _CtorInfo] = {}


def _ctor_info(name: str, schema: dict) -> _CtorInfo:
    info = _INFO.get(name)
    if info is not None:
        return info
    if name not in schema:
        raise KeyError(f"unknown TL constructor: {name!r}")
    cid, fields = schema[name]
    allowed, required, groups = _field_info(name, fields)
    info = _CtorInfo()
    info.cid = cid
    info.fields = fields
    info.allowed = allowed | {"_"}
    info.required = required
    info.groups = groups
    specs = []
    for fname, ftype, _flag in fields:
        if ftype in _PEER_COERCE:
            specs.append((fname, ftype, False))
        elif ftype.startswith("Vector<") and ftype[7:-1] in _PEER_COERCE:
            specs.append((fname, ftype[7:-1], True))
    info.coerce = tuple(specs)
    info.renames = any(f[0] in _PY_KEYWORDS for f in fields)
    info.cls = _load_class(name)
    if schema is _schema_ref():
        _INFO[name] = info
    return info


def _schema_ref() -> dict:
    from ..generated._tl_schema import _SCHEMA
    return _SCHEMA


def _coerce_specs(obj: dict, specs: tuple) -> dict:
    changed: dict | None = None
    for fname, ftype, is_vector in specs:
        val = obj.get(fname)
        if val is None:
            continue
        if is_vector:
            if not isinstance(val, list):
                continue
            new = [_coerce_peer(v, ftype) for v in val]
            if all(a is b for a, b in zip(new, val)):
                continue
        else:
            new = _coerce_peer(val, ftype)
            if new is val:
                continue
        if changed is None:
            changed = dict(obj)
        changed[fname] = new
    return obj if changed is None else changed


def serialize_object(obj: dict, schema: dict) -> bytes:
    name = obj["_"]
    info = _INFO.get(name) or _ctor_info(name, schema)
    if info.coerce and info.cls is None:
        obj = _coerce_specs(obj, info.coerce)
    extra = obj.keys() - info.allowed
    if extra:
        raise TLEncodeError(f"{name}: unknown field(s) {sorted(extra)}")
    for f in info.required:
        if obj.get(f) is None:
            missing = [m for m in info.required if obj.get(m) is None]
            raise TLEncodeError(f"{name}: missing required field(s) {missing}")
    if info.groups:
        for members, valued, flags_only in info.groups:
            if any((obj.get(m) is True) if m in flags_only else (obj.get(m) is not None) for m in members):
                absent = [v for v in valued if obj.get(v) is None]
                if absent:
                    raise TLEncodeError(f"{name}: {list(members)} share one flag and must be provided together, missing {absent}")

    cls = info.cls
    if cls is not None:
        if info.renames:
            kw = {(k + "_" if k in _PY_KEYWORDS else k): v for k, v in obj.items() if k != "_"}
        else:
            kw = dict(obj)
            del kw["_"]
        try:
            inst = cls(**kw)
        except TypeError:
            inst = None
        if inst is not None:
            return inst.to_bytes()
        if info.coerce:
            obj = _coerce_specs(obj, info.coerce)

    return _serialize_generic(obj, info.cid, info.fields, schema)


def _serialize_generic(obj: dict, cid: int, fields: list, schema: dict) -> bytes:
    chunks: list[bytes] = [_pack_uint32(cid)]
    flag_words: dict[str, int] = {}
    for fname, ftype, flag in fields:
        if flag is None:
            continue
        group, bit = flag
        flag_words.setdefault(group, 0)
        val = obj.get(fname)
        if (val if ftype in ("true", "True") else val is not None):
            flag_words[group] |= (1 << bit)

    at: dict[int, list[str]] = {}
    for group, idx in _flag_markers(obj.get("_", "")).items():
        at.setdefault(idx, []).append(group)
    emitted: set[str] = set()

    for i, (fname, ftype, flag) in enumerate(fields):
        for group in at.get(i, ()):
            chunks.append(_pack_uint32(flag_words.get(group, 0)))
            emitted.add(group)
        if flag is not None:
            group, bit = flag
            if group not in emitted:
                chunks.append(_pack_uint32(flag_words.get(group, 0)))
                emitted.add(group)
            if not (flag_words.get(group, 0) & (1 << bit)):
                continue
        val = obj.get(fname)
        if val is None:
            continue
        chunks.append(_serialize_field(val, ftype, schema))
    for group in at.get(len(fields), ()):
        chunks.append(_pack_uint32(flag_words.get(group, 0)))

    return b"".join(chunks)


def _serialize_field(val: Any, ftype: str, schema: dict) -> bytes:
    if ftype in _LONG_TYPES:
        return _pack_int64(val)
    if ftype == "int":
        return _pack_int32(val)
    if ftype == "double":
        return _pack_double(float(val))
    if ftype == "Bool":
        return _pack_bool(val)
    if ftype == "string":
        return _pack_string(val)
    if ftype == "bytes":
        return _pack_bytes(val.encode() if isinstance(val, str) else bytes(val))
    if ftype in _INT128_TYPES:
        return val.to_bytes(16, "little", signed=False)
    if ftype in _INT256_TYPES:
        return val.to_bytes(32, "little", signed=False)
    if ftype in _TRUE_TYPES:
        return b""
    if ftype.startswith(("Vector<", "vector<")):
        inner = ftype[7:-1]
        n = len(val)
        if inner in _LONG_TYPES:
            body = struct.pack(f"<{n}q", *val)
        elif inner == "int":
            body = struct.pack(f"<{n}i", *val)
        elif inner in _PEER_COERCE:
            body = b"".join(_ser_peer(v, inner, schema) for v in val)
        else:
            body = b"".join(_serialize_field(v, inner, schema) for v in val)
        return _VECTOR_HDR + _pack_u32_raw(n) + body
    if ftype in _PEER_COERCE:
        return _ser_peer(val, ftype, schema)
    return _ser(val, schema)
