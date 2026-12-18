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

"""
Raw TL API proxy. Usage:

    await client.raw.messages.GetHistory(peer="@durov", limit=10)

Peer fields auto-resolve, required int fields default to 0, random_id is auto-generated.
"""

from __future__ import annotations

import random
import re
from typing import Any

_INT_TYPES   = {"int", "long", "int32", "int64", "int128", "int256", "Int", "Long"}


_FLOAT_TYPES = {"double"}


_STR_TYPES   = {"string"}


_BYTES_TYPES = {"bytes"}


_BOOL_TYPES  = {"Bool"}


_VECTOR_RE   = re.compile(r"[Vv]ector<(.+)>")


_MISSING = object()


def _auto_default(ftype: str) -> Any:
    """Return zero-value for required primitive field, or _MISSING for TL objects."""
    if ftype in _INT_TYPES:     return 0
    if ftype in _FLOAT_TYPES:   return 0.0
    if ftype in _STR_TYPES:     return ""
    if ftype in _BYTES_TYPES:   return b""
    if ftype in _BOOL_TYPES:    return False
    if _VECTOR_RE.match(ftype): return []
    return _MISSING  # TL object - user must provide


_PEER_FTYPES = {"InputPeer", "InputUser", "InputChannel"}


def _tl_name(namespace: str, class_name: str) -> str:
    """("messages", "GetHistory") → "messages.getHistory"
       ("_base",    "InputPeer")  → "inputPeer"
    """
    snake = class_name[0].lower() + class_name[1:]
    if namespace == "_base":
        return snake
    return f"{namespace}.{snake}"


class RawProxy:
    """Call any Telegram method as `app.raw.<namespace>.<Method>(**fields)`.

    `messages.getHistory` becomes `app.raw.messages.GetHistory`. Peer arguments
    accept usernames, `"me"`, IDs, `User` and `Chat` and are resolved for you.
    Required numbers, strings and lists you leave out default to `0`, `""` and
    `[]`, and `random_id` is generated. Optional arguments stay unset. The result
    is the TL data as a dict.
    """

    def __init__(self, client: Any) -> None:
        self._client = client

    def __getattr__(self, namespace: str) -> "NamespaceProxy":
        if namespace.startswith("_"):
            raise AttributeError(namespace)
        return NamespaceProxy(self._client, namespace)


class NamespaceProxy:
    """Exposes every function in the given namespace."""

    def __init__(self, client: Any, namespace: str) -> None:
        self._client    = client
        self._namespace = namespace

    def __getattr__(self, method_name: str) -> "MethodCaller":
        if method_name.startswith("_"):
            raise AttributeError(method_name)
        return MethodCaller(self._client, self._namespace, method_name)

    def __repr__(self) -> str:
        return f"NamespaceProxy({self._namespace!r})"


class MethodCaller:
    """Resolves peers, auto-fills primitive defaults, and invokes the TL function."""

    def __init__(self, client: Any, namespace: str, method: str) -> None:
        self._client    = client
        self._namespace = namespace
        self._method    = method

    async def __call__(self, **kwargs: Any) -> Any:
        from .generated import functions as _functions
        from .generated._tl_schema import _SCHEMA

        tl_key = _tl_name(self._namespace, self._method)

        ns_mod = getattr(_functions, self._namespace, None)
        if ns_mod is None:
            raise AttributeError(
                f"ferogram.raw has no namespace {self._namespace!r}. "
                f"Available: {[x for x in dir(_functions) if not x.startswith('_')]}"
            )

        cls = getattr(ns_mod, self._method, None)
        if cls is None:
            raise AttributeError(
                f"ferogram.raw.{self._namespace} has no method {self._method!r}"
            )

        if tl_key not in _SCHEMA:
            raise KeyError(f"TL schema has no entry for {tl_key!r}")

        _cid, schema_fields = _SCHEMA[tl_key]

        for fname, ftype, flag_bit in schema_fields:
            if fname not in kwargs:
                continue
            if (ftype in _PEER_FTYPES
                    and not isinstance(kwargs[fname], dict)
                    and not hasattr(kwargs[fname], "to_dict")):
                kwargs[fname] = await self._client._resolve_peer(kwargs[fname])

        # Generate random_id BEFORE auto-defaults so _auto_default("long")==0
        # doesn't clobber it, causing Telegram to reject with RANDOM_ID_EMPTY.
        if "random_id" in {f[0] for f in schema_fields} and "random_id" not in kwargs:
            kwargs["random_id"] = random.randint(-(2**63), 2**63 - 1)

        for fname, ftype, flag_bit in schema_fields:
            if flag_bit is not None:
                continue           # optional - skip
            if fname in kwargs:
                continue           # user provided - skip
            default = _auto_default(ftype)
            if default is not _MISSING:
                kwargs[fname] = default

        try:
            fn = cls(**kwargs)
        except TypeError as e:
            raise TypeError(
                f"client.raw.{self._namespace}.{self._method}() - {e}\n"
                f"Required fields: {[f[0] for f in schema_fields if f[2] is None]}"
            ) from e

        return await self._client.invoke(fn)

    def __repr__(self) -> str:
        return f"MethodCaller({self._namespace!r}, {self._method!r})"
