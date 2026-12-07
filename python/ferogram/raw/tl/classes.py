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

"""Constructor class lookup and field metadata."""

from __future__ import annotations

import keyword as _keyword

# constructor name -> generated class; populated lazily on first serialize call.
# Covers both raw/generated/types (nested field values, e.g. inputPeerChannel)
# and raw/generated/functions (top-level RPC requests). Keyed by name (not CID,
# unlike _CID_TO_CLASS below) since that's what obj["_"] carries.
_NAME_TO_CLASS: dict[str, type] | None = None


_FIELD_INFO: dict[str, tuple[frozenset, tuple, tuple]] = {}


_PY_KEYWORDS = frozenset(_keyword.kwlist) | {"True", "False", "None", "self"}


_MARKERS: dict | None = None


_NO_MARKERS: dict = {}


def _flag_markers(name: str) -> dict:
    global _MARKERS
    if _MARKERS is None:
        from ..generated import _tl_schema
        _MARKERS = getattr(_tl_schema, "_FLAG_MARKERS", {})
    return _MARKERS.get(name, _NO_MARKERS)


def _field_info(name: str, fields: list) -> tuple[frozenset, tuple, tuple]:
    info = _FIELD_INFO.get(name)
    if info is None:
        members: dict[tuple, list[tuple[str, bool]]] = {}
        for fname, ftype, flag in fields:
            if flag is not None:
                members.setdefault(flag, []).append((fname, ftype in ("true", "True")))
        groups = tuple(
            (tuple(n for n, _ in m), tuple(n for n, t in m if not t), frozenset(n for n, t in m if t))
            for m in members.values()
            if len(m) > 1 and any(not t for _, t in m)
        )
        info = (
            frozenset(f[0] for f in fields),
            tuple(f[0] for f in fields if f[2] is None and f[1] not in ("true", "True")),
            groups,
        )
        _FIELD_INFO[name] = info
    return info


_CLASS_CACHE: dict[str, type | None] = {}


def _load_class(name: str) -> type | None:
    cls = _CLASS_CACHE.get(name)
    if cls is None and name not in _CLASS_CACHE:
        import importlib

        from ..generated import _tl_schema
        entry = _tl_schema._CLASS_INDEX.get(name)
        if entry is not None:
            module = importlib.import_module(f"..generated.{entry[0]}.{entry[1]}", __package__)
            cls = getattr(module, entry[2])
        _CLASS_CACHE[name] = cls
    return cls


def _ensure_serialize_dispatch() -> dict[str, type]:
    global _NAME_TO_CLASS
    if _NAME_TO_CLASS is None:
        from ..generated import _tl_schema
        _NAME_TO_CLASS = {n: _load_class(n) for n in _tl_schema._CLASS_INDEX}
    return _NAME_TO_CLASS
