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


def inner(m: Any) -> Any:
    return getattr(m, "message", m)


def text_of(m: Any) -> str:
    return getattr(inner(m), "text", None) or ""


def chat_id_of(m: Any) -> int | None:
    return getattr(inner(m), "chat_id", None)


def sender_id_of(m: Any) -> int | None:
    return getattr(inner(m), "sender_id", None)


def _attr(name: str, default: Any = False):
    return lambda m: getattr(inner(m), name, default)


def _is_post(m: Any) -> bool:
    msg = inner(m)
    if (getattr(msg, "raw", None) or {}).get("post"):
        return True
    peer = getattr(msg, "peer_id", None)
    if isinstance(peer, dict) and peer:
        return peer.get("_") == "peerChannel" and sender_id_of(m) is None
    return sender_id_of(m) is None


def _flag(name: str, fn) -> Filter:
    return create(fn, name)


all_updates = _flag("all_updates", lambda _: True)
private = _flag("private", lambda m: (chat_id_of(m) or 0) > 0)
group = _flag("group", lambda m: (chat_id_of(m) or 0) < 0 and not _is_post(m))
channel = _flag("channel", lambda m: (chat_id_of(m) or 0) < 0 and _is_post(m))
text = _flag("text", lambda m: bool(text_of(m)))
def _has(name: str) -> Filter:
    return _flag(name, lambda m: _attr(name, None)(m) is not None)


photo, document, video, audio, voice, sticker = map(_has, ("photo", "document", "video", "audio", "voice", "sticker"))
media = _flag("media", _attr("has_media"))
outgoing = _flag("outgoing", _attr("out"))
incoming = _flag("incoming", lambda m: not _attr("out", True)(m))
mentioned = _flag("mentioned", _attr("mentioned"))
album = _flag("album", lambda m: _attr("grouped_id", None)(m) is not None)
reply = _flag("reply", lambda m: _attr("reply_to_message_id", None)(m) is not None)
forwarded = _flag("forwarded", lambda m: _attr("forward_from_id", None)(m) is not None)
via_bot = _flag("via_bot", lambda m: _attr("via_bot_id", None)(m) is not None)
pinned = _flag("pinned", _attr("pinned"))
bot = _flag("bot", lambda m: bool(getattr(getattr(inner(m), "from_user", None), "is_bot", False)))
no_bot = _flag("no_bot", lambda m: not bot(m))
scheduled = _flag("scheduled", lambda m: getattr(m, "date", 0) == 0)


def command(*names: str, prefix: str = "/") -> Filter:
    """Match messages that start with a bot command::

        @app.on_message(filters.command("start", "help"))

    `names` are matched without the prefix and ignoring case. `prefix` defaults
    to `"/"`. `/start@mybot` matches only if `mybot` is your own username, which the
    client learns in `start()`. The arguments after the command are available as
    `message.args`.
    """
    wanted = {n.lstrip(prefix).lower() for n in names}

    def check(m: Any) -> bool:
        t = text_of(m)
        if not t.startswith(prefix):
            return False
        parts = t[len(prefix):].split()
        if not parts:
            return False
        cmd, _, target = parts[0].partition("@")
        if cmd.lower() not in wanted:
            return False
        if target:
            own = getattr(getattr(inner(m), "_client", None), "_me_username", None)
            if own and target.lower() != own:
                return False
        return True

    return create(check, f"command({', '.join(names)})")


def regex(value, flags: int = 0) -> Filter:
    """Match messages whose text contains a match for `value`.

    `value` is a pattern string or a compiled `re.Pattern`, searched with
    `re.search`. `flags` are passed to `re.compile` when `value` is a string.
    """
    rx = pattern(value, flags)
    return create(lambda m: bool(rx.search(text_of(m))), "regex")


def text_contains(substr: str, case_sensitive: bool = False) -> Filter:
    """Match messages whose text contains `substr`. Case-insensitive unless `case_sensitive=True`."""
    sub = substr if case_sensitive else substr.lower()

    def check(m: Any) -> bool:
        t = text_of(m)
        return sub in (t if case_sensitive else t.lower())

    return create(check, "text_contains")


def startswith(prefix: str) -> Filter:
    """Match messages whose text starts with `prefix`. Case-sensitive."""
    return create(lambda m: text_of(m).startswith(prefix), "startswith")


def endswith(suffix: str) -> Filter:
    """Match messages whose text ends with `suffix`. Case-sensitive."""
    return create(lambda m: text_of(m).endswith(suffix), "endswith")


def user(*user_ids: int) -> Filter:
    """Match messages sent by any of the given user IDs."""
    ids = set(user_ids)
    return create(lambda m: sender_id_of(m) in ids, "user")


def chat(*chat_ids: int) -> Filter:
    """Match messages in any of the given chat IDs."""
    ids = set(chat_ids)
    return create(lambda m: chat_id_of(m) in ids, "chat")


def min_length(n: int) -> Filter:
    """Match messages whose text has at least `n` characters."""
    return create(lambda m: len(getattr(m, "text", None) or "") >= n, "min_length")


def max_length(n: int) -> Filter:
    """Match messages whose text has at most `n` characters."""
    return create(lambda m: len(getattr(m, "text", None) or "") <= n, "max_length")
