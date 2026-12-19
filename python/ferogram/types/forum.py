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

from dataclasses import dataclass, field

from ._util import _bool, _int, _str


@dataclass
class ForumTopic:
    """A topic of a forum supergroup, as returned by `get_forum_topics()`."""
    id: int
    """Topic ID."""
    title: str
    """Title of the topic."""
    icon_color: int
    """Color of the topic icon as an RGB integer."""
    icon_emoji_id: int | None
    """ID of the custom emoji used as the icon, or None."""
    top_message: int
    """ID of the latest message in the topic."""
    unread_count: int
    """Number of unread messages."""
    closed: bool
    """True if the topic is closed."""
    pinned: bool
    """True if the topic is pinned."""
    hidden: bool
    """True if the topic is hidden."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict) -> "ForumTopic":
        return cls(
            id=_int(d, "id"),
            title=_str(d, "title"),
            icon_color=_int(d, "icon_color"),
            icon_emoji_id=d.get("icon_emoji_id"),
            top_message=_int(d, "top_message"),
            unread_count=_int(d, "unread_count"),
            closed=_bool(d, "closed"),
            pinned=_bool(d, "pinned"),
            hidden=_bool(d, "hidden"),
            raw=d,
        )

    def __repr__(self) -> str:
        return f"ForumTopic(id={self.id}, title={self.title!r})"
