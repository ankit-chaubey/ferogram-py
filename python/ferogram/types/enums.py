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

from enum import Enum



class StrEnum(str, Enum):
    def __str__(self) -> str:
        return str(self.value)


class ChatAction(StrEnum):
    TYPING          = "typing"
    UPLOAD_PHOTO    = "upload_photo"
    RECORD_VIDEO    = "record_video"
    UPLOAD_VIDEO    = "upload_video"
    RECORD_AUDIO    = "record_audio"
    UPLOAD_AUDIO    = "upload_audio"
    UPLOAD_DOCUMENT = "upload_document"
    CHOOSE_STICKER  = "choose_sticker"
    RECORD_ROUND    = "record_round"
    UPLOAD_ROUND    = "upload_round"
    CANCEL          = "cancel"


class PrivacyKey(StrEnum):
    STATUS_TIMESTAMP = "status_timestamp"
    CHAT_INVITE      = "chat_invite"
    CALL             = "call"
    FORWARDS         = "forwards"
    PROFILE_PHOTO    = "profile_photo"
    PHONE_NUMBER     = "phone_number"
    VOICE_MESSAGES   = "voice_messages"
    BIO              = "bio"
    BIRTHDAY         = "birthday"


class PrivacyRule(StrEnum):
    ALLOW_ALL         = "allow_all"
    ALLOW_CONTACTS    = "allow_contacts"
    DISALLOW_ALL      = "disallow_all"
    DISALLOW_CONTACTS = "disallow_contacts"


class ChatType(StrEnum):
    PRIVATE    = "private"
    GROUP      = "group"
    SUPERGROUP = "supergroup"
    CHANNEL    = "channel"
    COMMUNITY  = "community"


class ParseMode(StrEnum):
    MARKDOWN = "markdown"
    HTML     = "html"

    @classmethod
    def _missing_(cls, value: object):
        if isinstance(value, str):
            name = value.strip().lower()
            if name in ("md", "markdown"):
                return cls.MARKDOWN
            if name == "html":
                return cls.HTML
        return None
