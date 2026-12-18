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

from typing import Any

from .base import RawUpdate, Update
from .members import ChatBoost, JoinRequest, ParticipantUpdate
from .messages import EditedMessage, MessageDeletion, MessageReaction, NewMessage, PollVote
from .payments import PreCheckoutQuery, ShippingAddress, ShippingQuery
from .presence import BotStopped, ChatActionUpdate, UserStatus
from .queries import CallbackQuery, InlineQuery, InlineSend

__all__ = [
    "BotStopped", "CallbackQuery", "ChatActionUpdate", "ChatBoost", "EditedMessage",
    "InlineQuery", "InlineSend", "JoinRequest", "MessageDeletion", "MessageReaction",
    "NewMessage", "ParticipantUpdate", "PollVote", "PreCheckoutQuery", "RawUpdate",
    "ShippingAddress", "ShippingQuery", "Update", "UserStatus",
]

_UPDATE_FACTORIES: dict[str, type] = {
    "message":            NewMessage,
    "edited_message":     EditedMessage,
    "message_deleted":    MessageDeletion,
    "callback_query":     CallbackQuery,
    "inline_query":       InlineQuery,
    "inline_send":        InlineSend,
    "user_status":        UserStatus,
    "chat_action":        ChatActionUpdate,
    "participant_update": ParticipantUpdate,
    "join_request":       JoinRequest,
    "message_reaction":   MessageReaction,
    "poll_vote":          PollVote,
    "bot_stopped":        BotStopped,
    "shipping_query":     ShippingQuery,
    "pre_checkout_query": PreCheckoutQuery,
    "chat_boost":         ChatBoost,
    "raw_update":         RawUpdate,
}


def wrap_update(event_type: str, raw: dict) -> Any:
    """Wrap a raw update dict in the class registered for `event_type`, or in
    `RawUpdate` when the type is unknown.
    """
    factory = _UPDATE_FACTORIES.get(event_type)
    if factory is None:
        return RawUpdate.from_tl(raw)
    return factory.from_tl(raw)
