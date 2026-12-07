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

"""Peer coercion and field resolution for serialization."""

from __future__ import annotations

from typing import Any


def _resolve(v: Any) -> Any:
    """
    Accept typed TL object, raw dict, list of either, or primitive.
    Powers styles 1-3:
      dict style:     {"_": "inputPeerChannel", ...}  -> passthrough
      typed style:  InputPeerChannel(...)            -> .to_dict()
      callable style: await client(req)               -> same objects, __call__ handles it
    """
    if v is None:
        return None
    if hasattr(v, "to_dict"):
        return v.to_dict()
    if isinstance(v, list):
        return [_resolve(i) for i in v]
    return v


_VECTOR_HDR = b"\x15\xc4\xb5\x1c"


_BOOL_TRUE  = 0x997275b5


_BOOL_FALSE = 0xbc799737


_VECTOR_CID = 0x1cb5c415


_LONG_TYPES   = {"long", "int64"}


_INT128_TYPES = {"int128"}


_INT256_TYPES = {"int256"}


_TRUE_TYPES   = {"true", "True"}


# Peer-family constructors that can stand in for each other, keyed by the declared
# field type. The wire format needs the constructor of the declared type: sending an
# `inputPeerChannel` where an `InputChannel` is expected puts the wrong id on the wire.
# Each pair has identical fields, so the swap only changes the constructor.
_PEER_COERCE: dict[str, dict[str, str]] = {
    "InputChannel": {
        "inputPeerChannel": "inputChannel",
        "inputPeerChannelFromMessage": "inputChannelFromMessage",
        "inputPeerEmpty": "inputChannelEmpty",
    },
    "InputUser": {
        "inputPeerUser": "inputUser",
        "inputPeerUserFromMessage": "inputUserFromMessage",
        "inputPeerSelf": "inputUserSelf",
        "inputPeerEmpty": "inputUserEmpty",
    },
    "InputPeer": {
        "inputChannel": "inputPeerChannel",
        "inputChannelFromMessage": "inputPeerChannelFromMessage",
        "inputChannelEmpty": "inputPeerEmpty",
        "inputUser": "inputPeerUser",
        "inputUserFromMessage": "inputPeerUserFromMessage",
        "inputUserSelf": "inputPeerSelf",
        "inputUserEmpty": "inputPeerEmpty",
    },
}


def _coerce_peer(val: Any, ftype: str) -> Any:
    if type(val) is not dict:
        if hasattr(val, "to_dict"):
            val = val.to_dict()
        if not isinstance(val, dict):
            return val
    target = _PEER_COERCE[ftype].get(val.get("_"))
    if target is not None:
        return {**val, "_": target}
    return val


def _coerce_peer_fields(obj: dict, fields: list) -> dict:
    """Return `obj` with peer-typed fields rewritten to the constructor their type needs."""
    changed: dict | None = None
    for fname, ftype, _flag in fields:
        val = obj.get(fname)
        if val is None:
            continue
        if ftype in _PEER_COERCE:
            new = _coerce_peer(val, ftype)
            if new is val:
                continue
        elif ftype.startswith("Vector<") and ftype[7:-1] in _PEER_COERCE and isinstance(val, list):
            inner = ftype[7:-1]
            new = [_coerce_peer(v, inner) for v in val]
            if all(a is b for a, b in zip(new, val)):
                continue
        else:
            continue
        if changed is None:
            changed = dict(obj)
        changed[fname] = new
    return obj if changed is None else changed
