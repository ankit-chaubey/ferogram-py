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
from .enums import ChatType

_GROUP_LIMIT = 1_000_000_000


def _kind(d: dict) -> ChatType:
    t = d.get("_", "")
    if t.startswith("user"):
        return ChatType.PRIVATE
    if t.startswith("community"):
        return ChatType.COMMUNITY
    if t.startswith("channel"):
        return ChatType.SUPERGROUP if d.get("megagroup") or d.get("gigagroup") else ChatType.CHANNEL
    return ChatType.GROUP


def _peer_id(d: dict) -> int:
    t, i = d.get("_", ""), _int(d, "id")
    if t.startswith("user"):
        return i
    if t.startswith(("channel", "community")):
        return -(_GROUP_LIMIT + i)
    return -i


@dataclass
class Chat:
    """A chat of any kind: a private chat, a group, a supergroup, a channel or a
    community.

    IDs follow the Bot API convention. Users are positive, basic groups are
    negative, and channels, supergroups and communities are below -1000000000.
    """
    id: int
    """Chat ID in the Bot API form."""
    title: str
    """Title of a group or channel, or the full name for a private chat."""
    username: str | None
    """Public username without the `@`, or None."""
    type: ChatType
    """The kind of chat, as a `ChatType`."""
    is_channel: bool
    """True for channels and supergroups, which Telegram represents as channels."""
    is_megagroup: bool
    """True for supergroups."""
    is_gigagroup: bool
    """True for gigagroups, supergroups converted to broadcast mode."""
    is_broadcast: bool
    """True for broadcast channels."""
    is_community: bool
    """True for communities."""
    members_count: int | None
    """Number of members, or None when unknown."""
    access_hash: int
    """Access hash Telegram needs for raw `Input*` peers. 0 if unknown."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict) -> "Chat":
        t = d.get("_", "")
        if t.startswith("user"):
            title = f"{d.get('first_name') or ''} {d.get('last_name') or ''}".strip()
        else:
            title = _str(d, "title")
        return cls(
            id=_peer_id(d),
            title=title,
            username=d.get("username") or (d.get("usernames") or [{}])[0].get("username"),
            type=_kind(d),
            is_channel="channel" in t.lower(),
            is_megagroup=_bool(d, "megagroup"),
            is_gigagroup=_bool(d, "gigagroup"),
            is_broadcast=_bool(d, "broadcast"),
            is_community="community" in t.lower(),
            members_count=d.get("participants_count"),
            access_hash=_int(d, "access_hash"),
            raw=d,
        )

    @classmethod
    def stub(cls, chat_id: int, channel_post: bool = False) -> "Chat":
        """Build a `Chat` from just an ID, without any Telegram request.

        The type is worked out from the ID: positive is a private chat, negative is
        a basic group, and `-100...` is a supergroup, or a channel if
        `channel_post=True`. Title and username are empty and `access_hash` is 0,
        so use `get_chat()` when you need the real details.
        """
        if chat_id > 0:
            kind = ChatType.PRIVATE
        elif chat_id > -_GROUP_LIMIT:
            kind = ChatType.GROUP
        else:
            kind = ChatType.CHANNEL if channel_post else ChatType.SUPERGROUP
        return cls(
            id=chat_id, title="", username=None, type=kind,
            is_channel=kind in (ChatType.CHANNEL, ChatType.SUPERGROUP),
            is_megagroup=kind == ChatType.SUPERGROUP, is_gigagroup=False,
            is_broadcast=kind == ChatType.CHANNEL, is_community=False,
            members_count=None, access_hash=0,
        )

    def __repr__(self) -> str:
        return f"Chat(id={self.id}, type={self.type.value}, title={self.title!r})"
