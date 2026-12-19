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

from ..types import Message
from ..types._util import _int, _peer_to_id
from .base import Update, channel_chat_id


@dataclass
class _MessageUpdate(Update):
    message: Message

    @classmethod
    def from_tl(cls, d: dict):
        inner = d.get("message")
        return cls(message=Message.from_tl(inner if isinstance(inner, dict) else d), raw=d)


class NewMessage(_MessageUpdate):
    """A new message, as a wrapper around `message`.

    Handlers added with `on_message()` receive the `Message` itself, not this
    wrapper.
    """


class EditedMessage(_MessageUpdate):
    """An edited message, as a wrapper around `message`.

    Handlers added with `on_edited_message()` receive the `Message` itself,
    not this wrapper.
    """


@dataclass
class MessageDeletion(Update):
    """Messages were deleted. Delivered to `on_message_deleted()` handlers."""
    message_ids: list[int]
    """IDs of the deleted messages."""
    chat_id: int | None
    """ID of the chat, or None when Telegram doesn't say which one, as with private chats and basic groups."""

    @classmethod
    def from_tl(cls, d: dict) -> "MessageDeletion":
        return cls(
            message_ids=d.get("messages") or [],
            chat_id=channel_chat_id(d.get("channel_id")),
            raw=d,
        )


def _emoji(reaction: object) -> str:
    if not isinstance(reaction, dict):
        return ""
    if reaction.get("emoticon"):
        return reaction["emoticon"]
    return f"custom:{reaction['document_id']}" if reaction.get("document_id") else ""


@dataclass
class MessageReaction(Update):
    """The reactions on a message changed. Delivered to `on_message_reaction()`
    handlers.
    """
    chat_id: int
    """ID of the chat."""
    message_id: int
    """ID of the message."""
    actor_id: int | None
    """ID of who reacted, or None."""
    old_reactions: list[str]
    """The reactions before the change, as emoji strings. Custom emoji are written as `custom:<id>`."""
    new_reactions: list[str]
    """The reactions after the change, in the same form."""
    date: int
    """When it happened, as a Unix timestamp."""

    @classmethod
    def from_tl(cls, d: dict) -> "MessageReaction":
        new = d.get("new_reactions")
        if new is None:
            new = [r.get("reaction") for r in (d.get("reactions") or {}).get("results") or []]
        actor = d.get("actor")
        return cls(
            chat_id=_peer_to_id(d.get("peer")) or 0,
            message_id=_int(d, "msg_id"),
            actor_id=_peer_to_id(actor) if actor else None,
            old_reactions=[_emoji(r) for r in d.get("old_reactions") or []],
            new_reactions=[_emoji(r) for r in new],
            date=_int(d, "date"),
            raw=d,
        )

    async def get_message(self) -> Message | None:
        """Fetch the `Message` that was reacted to."""
        client = self._require_client()
        return await client.get_message(self.chat_id, self.message_id)


@dataclass
class PollVote(Update):
    """A user voted in a poll. Delivered to `on_poll_vote()` handlers."""
    poll_id: int
    """ID of the poll."""
    user_id: int | None
    """ID of the voter, or None."""
    options: list[bytes]
    """Identifier bytes of the options the voter chose."""

    @classmethod
    def from_tl(cls, d: dict) -> "PollVote":
        voter = d.get("peer")
        return cls(
            poll_id=_int(d, "poll_id"),
            user_id=_peer_to_id(voter) if voter else None,
            options=list(d.get("options") or []),
            raw=d,
        )

    async def get_sender(self) -> object:
        """Fetch the `User` who voted."""
        return await self._fetch_user(self.user_id)
