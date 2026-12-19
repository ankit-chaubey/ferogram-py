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

import struct
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from .message import Message


@dataclass
class InlineMessageId:
    """The identifier of a message sent through a bot in inline mode.

    These messages have no regular chat and message ID, so they are edited
    with `edit_inline_message()`. You get one from
    `CallbackQuery.inline_message_id` or `InlineSend.inline_message_id`.
    """
    dc_id: int
    """The data center that holds the message."""
    id_bytes: bytes
    """The packed message identifier."""

    @classmethod
    def from_tl(cls, d: dict) -> "InlineMessageId":
        if d.get("_") == "inputBotInlineMessageID64":
            packed = struct.pack("<qiq", d.get("owner_id", 0), d.get("id", 0), d.get("access_hash", 0))
        else:
            packed = struct.pack("<qq", d.get("id", 0), d.get("access_hash", 0))
        return cls(d.get("dc_id", 0), packed)

    def __repr__(self) -> str:
        return f"InlineMessageId(dc_id={self.dc_id}, len={len(self.id_bytes)})"


@dataclass
class InlineArticle:
    """An article result for `answer_inline_query()`. Picking it sends
    `message_text`.
    """
    id: str
    """Your own unique ID for the result."""
    title: str
    """Title of the result."""
    message_text: str
    """Text of the message sent when the user picks the result."""
    description: str | None = None
    """Short description shown under the title, or None."""
    url: str | None = None
    """URL attached to the result, or None."""
    thumb_url: str | None = None
    """URL of a thumbnail, or None."""
    reply_markup: object = None
    """Keyboard attached to the sent message, or None."""

    def _to_tuple(self) -> tuple:
        return ("article", self.id, self.title, self.message_text,
                self.description, self.url, self.thumb_url,
                None, None, None, None, self.reply_markup)


@dataclass
class InlinePhoto:
    """A photo result for `answer_inline_query()`."""
    id: str
    """Your own unique ID for the result."""
    title: str
    """Title of the result."""
    message_text: str
    """Text of the message sent when the user picks the result."""
    photo_url: str
    """URL of the photo."""
    photo_width: int = 0
    """Width of the photo in pixels."""
    photo_height: int = 0
    """Height of the photo in pixels."""
    description: str | None = None
    """Short description, or None."""
    thumb_url: str | None = None
    """URL of a thumbnail, or None."""
    mime_type: str = "image/jpeg"
    """MIME type of the photo. `image/jpeg` by default."""
    reply_markup: object = None
    """Keyboard attached to the sent message, or None."""

    def _to_tuple(self) -> tuple:
        return ("photo", self.id, self.title, self.message_text,
                self.description, None, self.thumb_url,
                self.photo_url, self.photo_width, self.photo_height,
                self.mime_type, self.reply_markup)


@dataclass
class InlineDocument:
    """A document result for `answer_inline_query()`."""
    id: str
    """Your own unique ID for the result."""
    title: str
    """Title of the result."""
    message_text: str
    """Text of the message sent when the user picks the result."""
    document_url: str
    """URL of the file."""
    mime_type: str
    """MIME type of the file."""
    description: str | None = None
    """Short description, or None."""
    thumb_url: str | None = None
    """URL of a thumbnail, or None."""
    reply_markup: object = None
    """Keyboard attached to the sent message, or None."""

    def _to_tuple(self) -> tuple:
        return ("document", self.id, self.title, self.message_text,
                self.description, self.document_url, self.thumb_url,
                None, 0, 0, self.mime_type, self.reply_markup)


def _inline_result_to_tuple(r: object) -> tuple:
    if isinstance(r, (InlineArticle, InlinePhoto, InlineDocument)):
        return r._to_tuple()
    return r  # type: ignore[return-value]


@dataclass
class CallbackAnswer:
    """What a bot answers when a callback button is pressed, from
    `request_callback_answer()` or `Message.click()`.
    """
    message: str | None
    """Text the bot wants to show, or None when it sent none."""
    alert: bool
    """True if the text is meant to be shown as an alert, not a short notice."""
    url: str | None
    """A URL to open, or None."""
    cache_time: int
    """Seconds this answer can be reused for the same button."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict) -> "CallbackAnswer":
        return cls(d.get("message"), bool(d.get("alert")), d.get("url"), d.get("cache_time", 0), d)


@dataclass
class InlineResult:
    """One result a bot returned for an inline query."""
    id: str
    """ID of the result, which `send_inline_bot_result()` takes."""
    type: str
    """Kind of result, for example `"article"`, `"photo"`, `"gif"` or `"video"`."""
    title: str | None
    """Title, or None."""
    description: str | None
    """Short description, or None."""
    url: str | None
    """URL attached to the result, or None."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict) -> "InlineResult":
        return cls(d.get("id", ""), d.get("type", ""), d.get("title"), d.get("description"), d.get("url"), d)


@dataclass
class InlineResults:
    """The answer of a bot to an inline query, from `get_inline_bot_results()`.

    It works like a list of `InlineResult`: you can iterate it, index it and
    take its `len()`.
    """
    query_id: int
    """ID of the query, which `send_inline_bot_result()` takes."""
    results: list[InlineResult]
    """The results."""
    next_offset: str | None
    """Pass this as `offset` to get the next page, or None when there is none."""
    gallery: bool
    """True if the results are meant to be shown as a gallery."""
    cache_time: int
    """Seconds the results can be reused for the same query."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""
    _client: Any = field(default=None, repr=False)
    _peer: Any = field(default=None, repr=False)

    @classmethod
    def from_tl(cls, d: dict) -> "InlineResults":
        return cls(
            d.get("query_id", 0),
            [InlineResult.from_tl(r) for r in d.get("results") or [] if isinstance(r, dict)],
            d.get("next_offset") or None,
            bool(d.get("gallery")),
            d.get("cache_time", 0),
            d,
        )

    def __len__(self) -> int:
        return len(self.results)

    def __iter__(self) -> Iterator[InlineResult]:
        return iter(self.results)

    def __getitem__(self, index: int) -> InlineResult:
        return self.results[index]

    async def send(self, result: "int | str | InlineResult" = 0, peer: Any = None, **options: Any) -> "Message":
        """Send one of the results and return the sent `Message`.

        `result` is a position in the list (default the first), a result ID or an
        `InlineResult`. `peer` is where to send it and defaults to the chat you
        passed to `get_inline_bot_results()`. The keyword arguments are those of
        `send_inline_bot_result()`.
        """
        if self._client is None:
            raise RuntimeError("this object has no client, so it cannot send")
        target = peer if peer is not None else self._peer
        if target is None:
            raise ValueError("pass the peer to send to")
        if isinstance(result, int):
            result = self.results[result]
        result_id = result.id if isinstance(result, InlineResult) else result
        return await self._client.send_inline_bot_result(target, self.query_id, result_id, **options)
