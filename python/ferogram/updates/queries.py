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
from typing import Any

from ..types import ChatType, Message, ParseMode
from ..types._util import _int, _peer_to_id, _str
from ..types.inline import InlineMessageId
from .base import Update

_PEER_TYPES = {
    "PM": ChatType.PRIVATE, "SameBotPM": ChatType.PRIVATE, "BotPM": ChatType.PRIVATE,
    "Chat": ChatType.GROUP, "Megagroup": ChatType.SUPERGROUP, "Broadcast": ChatType.CHANNEL,
}


@dataclass
class CallbackQuery(Update):
    """A press of an inline keyboard button. Delivered to `on_callback_query()`
    handlers.

    Call `answer()` so the button stops showing a loading state.
    """
    query_id: int
    """ID of the query. `answer()` uses it."""
    sender_id: int
    """ID of the user who pressed the button."""
    chat_id: int
    """ID of the chat that holds the message. For a private chat this is the user's ID."""
    message_id: int
    """ID of the message that holds the button, or 0 for messages sent through inline mode."""
    chat_instance: int
    """Identifier Telegram assigns to the chat the message is shown in."""
    data: bytes
    """The bytes set on the button, as bytes."""
    game_short_name: str
    """Short name of the game, for game buttons. Empty otherwise."""
    inline_message_id: InlineMessageId | None
    """An `InlineMessageId` for messages sent through inline mode, otherwise None."""

    @classmethod
    def from_tl(cls, d: dict) -> "CallbackQuery":
        msg_id = d.get("msg_id")
        inline = InlineMessageId.from_tl(msg_id) if isinstance(msg_id, dict) else None
        sender = _int(d, "user_id")
        return cls(
            query_id=_int(d, "query_id"),
            sender_id=sender,
            chat_id=_peer_to_id(d.get("peer")) or sender,
            message_id=0 if inline else _int(d, "msg_id"),
            chat_instance=_int(d, "chat_instance"),
            data=d.get("data") or b"",
            game_short_name=_str(d, "game_short_name"),
            inline_message_id=inline,
            raw=d,
        )

    async def answer(self, text: str | None = None, *, alert: bool = False, cache_time: int = 0) -> None:
        """Answer the query. `text` is shown to the user as a toast, or as an
        alert dialog when `alert` is True. `cache_time` is how many seconds
        Telegram may cache the answer.
        """
        await self._require_client().answer_callback_query(
            self.query_id, text=text, alert=alert, cache_time=cache_time,
        )

    async def respond(self, text: str, *, parse_mode: ParseMode | str | None = None,
                      reply_markup: Any = None) -> Message:
        """Send a new message to the chat that holds the button."""
        return await self._require_client().send_message(
            self.chat_id, text, parse_mode=parse_mode, reply_markup=reply_markup,
        )

    async def reply(self, text: str, *, parse_mode: ParseMode | str | None = None,
                    reply_markup: Any = None) -> Message:
        """Send a new message to the chat as a reply to the message that holds
        the button.
        """
        return await self._require_client().send_message(
            self.chat_id, text, reply_to=self.message_id,
            parse_mode=parse_mode, reply_markup=reply_markup,
        )

    async def edit_message_text(self, new_text: str, *, parse_mode: ParseMode | str | None = None,
                                reply_markup: Any = None) -> None:
        """Edit the text of the message that holds the button. For messages sent
        through inline mode, use `edit_inline_message()` with
        `inline_message_id` instead.
        """
        await self._require_client().edit_message(
            self.chat_id, self.message_id, new_text,
            parse_mode=parse_mode, reply_markup=reply_markup,
        )

    async def get_sender(self) -> Any:
        """Fetch the `User` who pressed the button."""
        return await self._fetch_user(self.sender_id)


@dataclass
class InlineQuery(Update):
    """A user typing `@yourbot query`. Delivered to `on_inline_query()` handlers.

    Answer it with `answer()`.
    """
    query_id: int
    """ID of the query. `answer()` uses it."""
    sender_id: int
    """ID of the user who typed the query."""
    query: str
    """The text typed after the bot's username."""
    offset: str
    """The `next_offset` you returned earlier. Empty on the first page."""
    chat_type: ChatType | None
    """The kind of chat the user is typing in, as a `ChatType`, or None."""
    location: tuple[float, float] | None
    """The user's location as a `(latitude, longitude)` tuple, or None."""

    @classmethod
    def from_tl(cls, d: dict) -> "InlineQuery":
        kind = ((d.get("peer_type") or {}).get("_") or "").removeprefix("inlineQueryPeerType")
        geo = d.get("geo")
        return cls(
            query_id=_int(d, "query_id"),
            sender_id=_int(d, "user_id"),
            query=_str(d, "query"),
            offset=_str(d, "offset"),
            chat_type=_PEER_TYPES.get(kind),
            location=(geo.get("lat", 0.0), geo.get("long", 0.0)) if isinstance(geo, dict) else None,
            raw=d,
        )

    async def answer(self, results: list, *, cache_time: int = 300, is_personal: bool = False,
                     next_offset: str | None = None,
                     switch_pm: "tuple[str, str] | None" = None) -> None:
        """Answer with a list of `InlineArticle`, `InlinePhoto` or
        `InlineDocument` results. Telegram caches them for `cache_time`
        seconds, per user when `is_personal` is True. Set `next_offset` to
        allow more pages, and `switch_pm` to a `(text, start_parameter)` tuple
        to show a button that opens a private chat with the bot.
        """
        await self._require_client().answer_inline_query(
            self.query_id, results, cache_time=cache_time,
            is_personal=is_personal, next_offset=next_offset, switch_pm=switch_pm,
        )

    async def get_sender(self) -> Any:
        """Fetch the `User` who sent the query."""
        return await self._fetch_user(self.sender_id)


@dataclass
class InlineSend(Update):
    """A user picked one of your inline results. Delivered to `on_inline_send()`
    handlers.

    Telegram only sends these when inline feedback is enabled for the bot in
    BotFather.
    """
    query_id: str
    """ID of the inline query."""
    sender_id: int
    """ID of the user who picked the result."""
    result_id: str
    """The ID you gave the result."""
    inline_message_id: InlineMessageId | None
    """An `InlineMessageId` for the sent message, or None."""

    @classmethod
    def from_tl(cls, d: dict) -> "InlineSend":
        msg_id = d.get("msg_id")
        return cls(
            query_id=_str(d, "query_id"),
            sender_id=_int(d, "user_id"),
            result_id=_str(d, "id"),
            inline_message_id=InlineMessageId.from_tl(msg_id) if isinstance(msg_id, dict) else None,
            raw=d,
        )

    async def get_sender(self) -> Any:
        """Fetch the `User` who picked the result."""
        return await self._fetch_user(self.sender_id)
