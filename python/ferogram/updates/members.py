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

from dataclasses import dataclass

from ..types import ChatMember
from ..types.enums import StrEnum
from ..types._util import _bool, _int, _peer_to_id
from .base import Update, channel_chat_id


def _member(d: object) -> ChatMember | None:
    return ChatMember.from_tl(d) if isinstance(d, dict) and d else None


@dataclass
class ParticipantUpdate(Update):
    """A member of a channel or supergroup joined, left, was promoted, was banned
    or otherwise changed. Delivered to `on_participant_update()` handlers.
    """
    class Action(StrEnum):
        """What happened to the member: `JOINED`, `LEFT`, `PROMOTED`, `BANNED` or
        `UPDATED`.
        """
        JOINED = "joined"
        LEFT = "left"
        PROMOTED = "promoted"
        BANNED = "banned"
        UPDATED = "updated"

    chat_id: int | None
    """ID of the chat, or None when unknown."""
    actor_id: int
    """ID of the user who made the change."""
    user_id: int
    """ID of the user it affected."""
    date: int
    """When it happened, as a Unix timestamp."""
    action: Action
    """What happened, as a `ParticipantUpdate.Action`."""
    old_member: ChatMember | None
    """The membership before the change as a `ChatMember`, or None."""
    new_member: ChatMember | None
    """The membership after the change as a `ChatMember`, or None."""
    invite_link: str | None
    """The invite link used to join, or None."""
    via_chatlist: bool
    """True if the user joined through a chat folder invite."""

    @classmethod
    def _action(cls, prev: object, new: object) -> "ParticipantUpdate.Action":
        if not isinstance(new, dict) or not new:
            return cls.Action.LEFT if prev else cls.Action.UPDATED
        kind = new.get("_", "")
        if "Banned" in kind:
            return cls.Action.LEFT if new.get("left") else cls.Action.BANNED
        if "Admin" in kind or "Creator" in kind:
            return cls.Action.PROMOTED
        return cls.Action.UPDATED if prev else cls.Action.JOINED

    @classmethod
    def from_tl(cls, d: dict) -> "ParticipantUpdate":
        prev, new = d.get("prev_participant"), d.get("new_participant")
        return cls(
            chat_id=channel_chat_id(d.get("channel_id")),
            actor_id=_int(d, "actor_id"),
            user_id=_int(d, "user_id"),
            date=_int(d, "date"),
            action=cls._action(prev, new),
            old_member=_member(prev),
            new_member=_member(new),
            invite_link=(d.get("invite") or {}).get("link"),
            via_chatlist=_bool(d, "via_chatlist"),
            raw=d,
        )

    async def get_user(self) -> object:
        """Fetch the `User` whose membership changed."""
        return await self._fetch_user(self.user_id)

    async def get_actor(self) -> object:
        """Fetch the `User` who made the change."""
        return await self._fetch_user(self.actor_id)


@dataclass
class JoinRequest(Update):
    """A user asked to join a chat that needs approval. Delivered to
    `on_join_request()` handlers.
    """
    chat_id: int | None
    """ID of the chat, or None when unknown."""
    user_id: int
    """ID of the user asking to join."""
    date: int
    """When the request was made, as a Unix timestamp."""

    @classmethod
    def from_tl(cls, d: dict) -> "JoinRequest":
        peer = d.get("peer")
        return cls(
            chat_id=_peer_to_id(peer) if peer else channel_chat_id(d.get("channel_id")),
            user_id=_int(d, "user_id"),
            date=_int(d, "date"),
            raw=d,
        )

    async def get_sender(self) -> object:
        """Fetch the `User` who asked to join."""
        return await self._fetch_user(self.user_id)


@dataclass
class ChatBoost(Update):
    """A chat received a boost. Delivered to `on_chat_boost()` handlers."""
    chat_id: int
    """ID of the boosted chat."""
    user_id: int | None
    """ID of the booster, or None."""
    date: int
    """When the boost was made, as a Unix timestamp."""
    expires: int
    """When the boost expires, as a Unix timestamp."""
    multiplier: int
    """Number of boosts it counts for."""
    is_gift: bool
    """True if the boost came from a gift."""
    is_giveaway: bool
    """True if the boost came from a giveaway."""

    @classmethod
    def from_tl(cls, d: dict) -> "ChatBoost":
        boost = d.get("boost") or {}
        return cls(
            chat_id=_peer_to_id(d.get("peer")) or 0,
            user_id=boost.get("user_id"),
            date=_int(boost, "date"),
            expires=_int(boost, "expires"),
            multiplier=_int(boost, "multiplier", 1),
            is_gift=_bool(boost, "gift"),
            is_giveaway=_bool(boost, "giveaway"),
            raw=d,
        )
