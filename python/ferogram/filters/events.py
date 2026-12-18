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

from typing import Any

from .base import Filter, create, pattern


def _data(q: Any) -> str:
    d = getattr(q, "data", None)
    return d.decode("utf-8", errors="replace") if isinstance(d, bytes) else d or ""


def data(value: str) -> Filter:
    """Match callback queries whose data equals `value`."""
    return create(lambda q: _data(q) == value, "data")


def data_regex(value, flags: int = 0) -> Filter:
    """Match callback queries whose data contains a match for `value`, a pattern string or compiled `re.Pattern`."""
    rx = pattern(value, flags)
    return create(lambda q: bool(rx.search(_data(q))), "data_regex")


def data_startswith(prefix: str) -> Filter:
    """Match callback queries whose data starts with `prefix`."""
    return create(lambda q: _data(q).startswith(prefix), "data_startswith")


def inline(value=None, flags: int = 0) -> Filter:
    """Match inline queries. With no `value` every query matches. Otherwise the
    query text must contain a match for `value`, a pattern string or compiled
    `re.Pattern`.
    """
    if value is None:
        return create(lambda q: True, "inline")
    rx = pattern(value, flags)
    return create(lambda q: bool(rx.search(getattr(q, "query", "") or "")), "inline")


def _eq(attr: str, value: Any, name: str) -> Filter:
    return create(lambda u: getattr(u, attr, None) == value, name)


online = create(lambda s: getattr(s, "online", False), "online")
offline = create(lambda s: not getattr(s, "online", True), "offline")


def status(value: str) -> Filter:
    """Match `UserStatus` updates with this status, for example `"online"` or `"recently"`."""
    return _eq("status", value, "status")


def action(name: str) -> Filter:
    """Match `ChatActionUpdate` updates with this action name, for example `"typing"`."""
    return _eq("action", name, "action")


typing = action("typing")


def reaction(*emojis: str) -> Filter:
    """Match `MessageReaction` updates where any of the given emoji is among the new reactions."""
    wanted = set(emojis)
    return create(lambda r: bool(set(getattr(r, "new_reactions", [])) & wanted), "reaction")


def participant_action(*actions: str) -> Filter:
    """Match `ParticipantUpdate` updates whose action is one of `actions`."""
    wanted = set(actions)
    return create(lambda p: getattr(p, "action", None) in wanted, "participant_action")


def update_type(name: str) -> Filter:
    """Match updates whose `type` attribute equals `name`."""
    return _eq("type", name, "update_type")


def poll_option(option: bytes) -> Filter:
    """Match `PollVote` updates that voted for this option."""
    return create(lambda v: option in getattr(v, "options", []), "poll_option")
