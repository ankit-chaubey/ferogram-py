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
    dc_id: int
    id_bytes: bytes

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
    id: str
    title: str
    message_text: str
    description: str | None = None
    url: str | None = None
    thumb_url: str | None = None
    reply_markup: object = None

    def _to_tuple(self) -> tuple:
        return ("article", self.id, self.title, self.message_text,
                self.description, self.url, self.thumb_url,
                None, None, None, None, self.reply_markup)


@dataclass
class InlinePhoto:
    id: str
    title: str
    message_text: str
    photo_url: str
    photo_width: int = 0
    photo_height: int = 0
    description: str | None = None
    thumb_url: str | None = None
    mime_type: str = "image/jpeg"
    reply_markup: object = None

    def _to_tuple(self) -> tuple:
        return ("photo", self.id, self.title, self.message_text,
                self.description, None, self.thumb_url,
                self.photo_url, self.photo_width, self.photo_height,
                self.mime_type, self.reply_markup)


@dataclass
class InlineDocument:
    id: str
    title: str
    message_text: str
    document_url: str
    mime_type: str
    description: str | None = None
    thumb_url: str | None = None
    reply_markup: object = None

    def _to_tuple(self) -> tuple:
        return ("document", self.id, self.title, self.message_text,
                self.description, self.document_url, self.thumb_url,
                None, 0, 0, self.mime_type, self.reply_markup)


def _inline_result_to_tuple(r: object) -> tuple:
    if isinstance(r, (InlineArticle, InlinePhoto, InlineDocument)):
        return r._to_tuple()
    return r  # type: ignore[return-value]
