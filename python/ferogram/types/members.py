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

from ._util import _bool, _int, _peer_to_id, _str
from .enums import StrEnum
from .user import User


@dataclass
class ChatMember:
    """A member of a chat, with their role.

    The `status` property sums up the role.
    """
    class Status(StrEnum):
        """The role of a member: `CREATOR`, `ADMIN`, `BANNED` or `MEMBER`."""
        CREATOR = "creator"
        ADMIN = "admin"
        BANNED = "banned"
        MEMBER = "member"

    user_id: int
    """ID of the member."""
    rank: str
    """The custom title of an admin. Empty if none."""
    is_admin: bool
    """True for admins, including the creator."""
    is_creator: bool
    """True for the creator of the chat."""
    is_banned: bool
    """True if the member is banned."""
    banned_until: int | None
    """When the ban ends as a Unix timestamp, or None. Telegram uses 0 for a ban that never ends."""
    joined_date: int | None
    """When the member joined as a Unix timestamp, if Telegram reports it, else None."""
    user: User | None = None
    """The `User` when the response carried the details, otherwise None."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict, users: dict | None = None) -> "ChatMember":
        t = d.get("_", "")
        uid = _int(d, "user_id") or _peer_to_id(d.get("peer")) or 0
        found = (users or {}).get(uid)
        return cls(
            user_id=uid,
            user=User.from_tl(found) if found else None,
            rank=_str(d, "rank"),
            is_admin="Admin" in t or "Creator" in t,
            is_creator="Creator" in t,
            is_banned="Banned" in t,
            banned_until=d.get("banned_rights", {}).get("until_date") if isinstance(d.get("banned_rights"), dict) else None,
            joined_date=d.get("date"),
            raw=d,
        )

    @property
    def status(self) -> "ChatMember.Status":
        """The role of the member as a `ChatMember.Status`."""
        if self.is_creator:
            return self.Status.CREATOR
        if self.is_admin:
            return self.Status.ADMIN
        return self.Status.BANNED if self.is_banned else self.Status.MEMBER

    def __repr__(self) -> str:
        return f"ChatMember(user_id={self.user_id}, status={self.status.value})"


@dataclass
class InviteLinkMember:
    """A user who joined, or asked to join, through an invite link."""
    user_id: int
    """ID of the user."""
    date: int
    """When the user joined or asked to join, as a Unix timestamp."""
    approved: bool
    """True if a join request was approved."""
    requested: bool
    """True if the user joined by request."""
    via_chatlist: bool
    """True if the user joined through a chat folder invite."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict) -> "InviteLinkMember":
        return cls(
            user_id=_int(d, "user_id"),
            date=_int(d, "date"),
            approved=_bool(d, "approved"),
            requested=_bool(d, "requested"),
            via_chatlist=_bool(d, "via_chatlist"),
            raw=d,
        )


@dataclass
class ReadParticipant:
    """A user who read a message, and when."""
    user_id: int
    """ID of the user who read the message."""
    date: int
    """When it was read, as a Unix timestamp."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict) -> "ReadParticipant":
        return cls(user_id=_int(d, "user_id"), date=_int(d, "date"), raw=d)


@dataclass
class AdminLogEvent:
    """An entry of a channel's admin log."""
    id: int
    """Event ID."""
    date: int
    """When it happened, as a Unix timestamp."""
    user_id: int
    """ID of the admin who acted."""
    action: dict
    """The raw TL dict describing what they did."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict) -> "AdminLogEvent":
        return cls(
            id=_int(d, "id"),
            date=_int(d, "date"),
            user_id=_int(d, "user_id"),
            action=d.get("action") or {},
            raw=d,
        )
