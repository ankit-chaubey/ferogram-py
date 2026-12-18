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

from __future__ import annotations

import inspect
import re
from typing import Any, Callable

Predicate = Callable[[Any], Any]


class Filter:
    """Base class of all filters.

    A filter is a callable that takes an update and returns a truthy or falsy
    value, and it can be sync or async. Combine filters with `&` (and), `|` (or)
    and `~` (not)::

        filters.private & (filters.photo | filters.document)

    Plain functions are accepted wherever a filter is, and can be combined
    with `&` and `|` once wrapped with `create()`.
    """
    name = "filter"

    def __call__(self, update: Any) -> Any:
        raise NotImplementedError

    def __and__(self, other: Predicate) -> Filter:
        return _And(self, wrap(other))

    def __rand__(self, other: Predicate) -> Filter:
        return _And(wrap(other), self)

    def __or__(self, other: Predicate) -> Filter:
        return _Or(self, wrap(other))

    def __ror__(self, other: Predicate) -> Filter:
        return _Or(wrap(other), self)

    def __invert__(self) -> Filter:
        return _Not(self)

    def __repr__(self) -> str:
        return f"<filter {self.name}>"


class _Fn(Filter):
    def __init__(self, fn: Predicate, name: str | None = None):
        self.fn = fn
        self.name = name or getattr(fn, "__name__", "filter")

    def __call__(self, update: Any) -> Any:
        return self.fn(update)


def wrap(f: Predicate) -> Filter:
    """Return `f` as a `Filter`. A `Filter` is returned unchanged."""
    return f if isinstance(f, Filter) else _Fn(f)


def create(fn: Predicate, name: str | None = None) -> Filter:
    """Turn a function into a `Filter` so it supports `&`, `|` and `~`::

        is_admin = filters.create(lambda m: m.sender_id in ADMINS, "is_admin")

    `fn` takes the update and returns a truthy or falsy value. `name` is only
    used in the filter's repr.
    """
    return _Fn(fn, name)


def pattern(value: str | re.Pattern, flags: int = 0) -> re.Pattern:
    """Compile `value` into a regular expression, or return it unchanged if it is already compiled."""
    return re.compile(value, flags) if isinstance(value, str) else value


async def _resume(pending, rest, update, short: bool) -> bool:
    if bool(await pending) == short:
        return short
    for p in rest:
        r = p(update)
        if inspect.isawaitable(r):
            r = await r
        if bool(r) == short:
            return short
    return not short


def _fold(parts, update, short: bool):
    it = iter(parts)
    for p in it:
        r = p(update)
        if inspect.isawaitable(r):
            return _resume(r, it, update, short)
        if bool(r) == short:
            return short
    return not short


class _And(Filter):
    def __init__(self, *parts: Filter):
        self.parts = parts
        self.name = " & ".join(p.name for p in parts)

    def __call__(self, update: Any) -> Any:
        return _fold(self.parts, update, False)


class _Or(Filter):
    def __init__(self, *parts: Filter):
        self.parts = parts
        self.name = " | ".join(p.name for p in parts)

    def __call__(self, update: Any) -> Any:
        return _fold(self.parts, update, True)


class _Not(Filter):
    def __init__(self, inner: Filter):
        self.inner = inner
        self.name = f"~{inner.name}"

    def __call__(self, update: Any) -> Any:
        r = self.inner(update)
        if inspect.isawaitable(r):
            return _negate(r)
        return not r


async def _negate(pending) -> bool:
    return not await pending


def and_(*filters: Predicate) -> Filter:
    """Pass if every filter passes. Same as combining them with `&`."""
    return _And(*map(wrap, filters))


def or_(*filters: Predicate) -> Filter:
    """Pass if any filter passes. Same as combining them with `|`."""
    return _Or(*map(wrap, filters))


def not_(f: Predicate) -> Filter:
    """Pass if the filter fails. Same as `~f`."""
    return _Not(wrap(f))


AND, OR, NOT = and_, or_, not_


async def passes(filters, update: Any) -> bool:
    """Return True if every filter in `filters` passes for `update`."""
    for f in filters:
        r = f(update)
        if inspect.isawaitable(r):
            r = await r
        if not r:
            return False
    return True
