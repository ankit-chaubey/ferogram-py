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

from dataclasses import dataclass, field

from ._util import _bool, _int, _peer_to_id
from .chat import Chat
from .enums import ChatType


@dataclass
class Dialog:
    """An entry in the chat list, as returned by `get_dialogs()`.

    Fields: `chat` (a `Chat`; only the ID is filled in when the chat isn't
    cached); `top_message_id`; `unread_count`, `unread_mentions_count` and
    `unread_reactions_count`; `pinned`; `folder_id` (None when the dialog
    isn't in a folder); and `raw`.
    """
    chat: Chat
    top_message_id: int
    unread_count: int
    unread_mentions_count: int
    unread_reactions_count: int
    pinned: bool
    folder_id: int | None
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_tl(cls, d: dict) -> "Dialog":
        chat = d.get("chat")
        if isinstance(chat, dict):
            found = Chat.from_tl(chat)
        else:
            cid = _peer_to_id(d.get("peer")) or -(1_000_000_000 + _int(d, "community_id"))
            found = Chat.stub(cid)
        return cls(
            chat=found,
            top_message_id=_int(d, "top_message"),
            unread_count=_int(d, "unread_count"),
            unread_mentions_count=_int(d, "unread_mentions_count"),
            unread_reactions_count=_int(d, "unread_reactions_count"),
            pinned=_bool(d, "pinned"),
            folder_id=d.get("folder_id"),
            raw=d,
        )

    @property
    def title(self) -> str:
        """The title of the chat."""
        return self.chat.title

    @property
    def is_community(self) -> bool:
        """True if the dialog is a community."""
        return self.chat.type is ChatType.COMMUNITY or self.raw.get("_") == "dialogCommunity"

    def __repr__(self) -> str:
        return f"Dialog(chat={self.chat!r}, unread={self.unread_count})"
