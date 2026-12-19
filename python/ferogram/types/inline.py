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
from dataclasses import dataclass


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
