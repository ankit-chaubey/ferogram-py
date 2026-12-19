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

from ..types import ChatAction
from ..types.enums import StrEnum
from ..types._util import _bool, _int, _peer_to_id
from .base import Update, channel_chat_id

_ACTIONS = {
    "sendMessageTypingAction": ChatAction.TYPING,
    "sendMessageUploadPhotoAction": ChatAction.UPLOAD_PHOTO,
    "sendMessageRecordVideoAction": ChatAction.RECORD_VIDEO,
    "sendMessageUploadVideoAction": ChatAction.UPLOAD_VIDEO,
    "sendMessageRecordAudioAction": ChatAction.RECORD_AUDIO,
    "sendMessageUploadAudioAction": ChatAction.UPLOAD_AUDIO,
    "sendMessageUploadDocumentAction": ChatAction.UPLOAD_DOCUMENT,
    "sendMessageChooseStickerAction": ChatAction.CHOOSE_STICKER,
    "sendMessageRecordRoundAction": ChatAction.RECORD_ROUND,
    "sendMessageUploadRoundAction": ChatAction.UPLOAD_ROUND,
    "sendMessageCancelAction": ChatAction.CANCEL,
}


@dataclass
class UserStatus(Update):
    """The online status of a user changed. Delivered to `on_user_status()`
    handlers.
    """
    class Status(StrEnum):
        """The status of a user: `ONLINE`, `OFFLINE`, `RECENTLY`, `LAST_WEEK`,
        `LAST_MONTH` or `EMPTY` when the status is hidden or unknown.
        """
        ONLINE = "online"
        OFFLINE = "offline"
        RECENTLY = "recently"
        LAST_WEEK = "last_week"
        LAST_MONTH = "last_month"
        EMPTY = "empty"

    user_id: int
    """ID of the user."""
    status: Status
    """The status, as a `UserStatus.Status`."""
    until: int | None
    """A Unix timestamp. When an online status expires, or when the user was last online. None for the other statuses."""

    @classmethod
    def from_tl(cls, d: dict) -> "UserStatus":
        st = d.get("status") or {}
        kind = (st.get("_") or "").removeprefix("userStatus")
        status = {
            "Online": cls.Status.ONLINE, "Offline": cls.Status.OFFLINE,
            "Recently": cls.Status.RECENTLY, "LastWeek": cls.Status.LAST_WEEK,
            "LastMonth": cls.Status.LAST_MONTH,
        }.get(kind, cls.Status.EMPTY)
        return cls(
            user_id=_int(d, "user_id"), status=status,
            until=st.get("expires") or st.get("was_online"), raw=d,
        )

    @property
    def online(self) -> bool:
        """True if the user is online now."""
        return self.status is self.Status.ONLINE

    async def get_sender(self) -> object:
        """Fetch the `User` whose status changed."""
        return await self._fetch_user(self.user_id)


@dataclass
class ChatActionUpdate(Update):
    """Someone started or stopped an action such as typing. Delivered to
    `on_chat_action()` handlers.
    """
    chat_id: int | None
    """ID of the chat, or None when unknown."""
    user_id: int | None
    """ID of the user who is acting, or None."""
    action: ChatAction | None
    """The action as a `ChatAction`, or None for actions this library doesn't map."""

    @classmethod
    def from_tl(cls, d: dict) -> "ChatActionUpdate":
        who = _peer_to_id(d.get("from_id")) if d.get("from_id") else d.get("user_id")
        chat_id = channel_chat_id(d.get("channel_id"))
        if chat_id is None:
            chat_id = -d["chat_id"] if d.get("chat_id") else d.get("user_id")
        action = d.get("action") or {}
        return cls(chat_id=chat_id, user_id=who, action=_ACTIONS.get(action.get("_")), raw=d)

    async def get_sender(self) -> object:
        """Fetch the `User` who is performing the action."""
        return await self._fetch_user(self.user_id)


@dataclass
class BotStopped(Update):
    """A user blocked or unblocked the bot. Delivered to `on_bot_stopped()`
    handlers.
    """
    user_id: int
    """ID of the user."""
    date: int
    """When it happened, as a Unix timestamp."""
    stopped: bool
    """True when the user blocked the bot, False when they unblocked it."""

    @classmethod
    def from_tl(cls, d: dict) -> "BotStopped":
        return cls(user_id=_int(d, "user_id"), date=_int(d, "date"), stopped=_bool(d, "stopped"), raw=d)

    async def get_sender(self) -> object:
        """Fetch the `User` who blocked or unblocked the bot."""
        return await self._fetch_user(self.user_id)
