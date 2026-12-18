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
    """Base class of the enums below. Members are strings, so they compare equal
    to their value and can be passed wherever a string is accepted.
    """
    def __str__(self) -> str:
        return str(self.value)


class ChatAction(StrEnum):
    """An action shown to others while you work on a message, such as typing.

    Pass one to `send_chat_action()`. `CANCEL` clears the current action. It
    is also the type of `ChatActionUpdate.action`.

    Values: `TYPING`, `UPLOAD_PHOTO`, `RECORD_VIDEO`, `UPLOAD_VIDEO`,
    `RECORD_AUDIO`, `UPLOAD_AUDIO`, `UPLOAD_DOCUMENT`, `CHOOSE_STICKER`,
    `RECORD_ROUND`, `UPLOAD_ROUND` and `CANCEL`.
    """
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
    """A privacy setting, for `get_privacy()` and `set_privacy()`.

    Values: `STATUS_TIMESTAMP` (last seen), `CHAT_INVITE`, `CALL`, `FORWARDS`,
    `PROFILE_PHOTO`, `PHONE_NUMBER`, `VOICE_MESSAGES`, `BIO` and `BIRTHDAY`.
    """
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
    """Who a privacy setting applies to, for `set_privacy()`.

    Values: `ALLOW_ALL`, `ALLOW_CONTACTS`, `DISALLOW_ALL` and
    `DISALLOW_CONTACTS`.
    """
    ALLOW_ALL         = "allow_all"
    ALLOW_CONTACTS    = "allow_contacts"
    DISALLOW_ALL      = "disallow_all"
    DISALLOW_CONTACTS = "disallow_contacts"


class ChatType(StrEnum):
    """The kind of a chat, as in `Chat.type`.

    Values: `PRIVATE`, `GROUP`, `SUPERGROUP`, `CHANNEL` and `COMMUNITY`.
    """
    PRIVATE    = "private"
    GROUP      = "group"
    SUPERGROUP = "supergroup"
    CHANNEL    = "channel"
    COMMUNITY  = "community"


class ParseMode(StrEnum):
    """How message text is parsed for formatting.

    Values: `MARKDOWN` and `HTML`. Plain strings work too, and `"md"` is
    accepted as an alias of `"markdown"`.
    """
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
