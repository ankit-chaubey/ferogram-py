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
from typing import Any

from ._util import _peer_to_id
from .chat import Chat
from .entity import MessageEntity
from .enums import ParseMode
from .media import Audio, Document, Media, Photo, Sticker, Video, Voice, parse_media
from .peer import Peer
from .user import User

_GROUP_LIMIT = 1_000_000_000


@dataclass
class Message:
    id: int
    text: str
    chat_id: int
    sender_id: int | None
    date: int
    edit_date: int | None
    reply_to_message_id: int | None
    forward_from_id: int | None
    media: Media | None
    entities: list[MessageEntity]
    views: int | None
    via_bot_id: int | None
    grouped_id: int | None
    out: bool
    mentioned: bool
    silent: bool
    pinned: bool
    raw: dict = field(default_factory=dict, repr=False)
    _client: Any = field(default=None, repr=False, compare=False)

    @classmethod
    def from_tl(cls, d: dict) -> "Message":
        get = d.get
        reply_to = get("reply_to") or {}
        fwd = get("fwd_from") or {}
        from_id = get("from_id")
        return cls(
            id=get("id") or 0,
            text=get("message") or "",
            chat_id=_peer_to_id(get("peer_id")) or 0,
            sender_id=_peer_to_id(from_id) if from_id else None,
            date=get("date") or 0,
            edit_date=get("edit_date"),
            reply_to_message_id=reply_to.get("reply_to_msg_id") if isinstance(reply_to, dict) else None,
            forward_from_id=_peer_to_id(fwd.get("from_id")) if isinstance(fwd, dict) else None,
            media=parse_media(get("media")),
            entities=[MessageEntity.from_tl(e) for e in get("entities") or [] if isinstance(e, dict)],
            views=get("views"),
            via_bot_id=get("via_bot_id"),
            grouped_id=get("grouped_id"),
            out=bool(get("out")),
            mentioned=bool(get("mentioned")),
            silent=bool(get("silent")),
            pinned=bool(get("pinned")),
            raw=d,
        )

    def _cached(self, kind: str, key: int) -> dict | None:
        store = getattr(self._client, "_entities", None)
        return store.get((kind, key)) if store else None

    @property
    def chat(self) -> Chat:
        cid = self.chat_id
        if cid > 0:
            found = self._cached("user", cid)
        elif cid > -_GROUP_LIMIT:
            found = self._cached("chat", -cid)
        else:
            found = self._cached("channel", -cid - _GROUP_LIMIT)
        return Chat.from_tl(found) if found else Chat.stub(cid, bool(self.raw.get("post")))

    @property
    def from_user(self) -> User | None:
        found = self._cached("user", self.sender_id) if self.sender_id and self.sender_id > 0 else None
        return User.from_tl(found) if found else None

    @property
    def args(self) -> str:
        parts = self.text.split(maxsplit=1)
        return parts[1].strip() if len(parts) > 1 else ""

    @property
    def caption(self) -> str | None:
        return self.text if self.has_media else None

    @property
    def has_media(self) -> bool:
        return bool(self.raw.get("media"))

    @property
    def photo(self) -> Photo | None:
        return self.media if isinstance(self.media, Photo) else None

    @property
    def document(self) -> Document | None:
        return self.media if type(self.media) is Document else None

    @property
    def video(self) -> Video | None:
        return self.media if isinstance(self.media, Video) else None

    @property
    def audio(self) -> Audio | None:
        return self.media if isinstance(self.media, Audio) else None

    @property
    def voice(self) -> Voice | None:
        return self.media if isinstance(self.media, Voice) else None

    @property
    def sticker(self) -> Sticker | None:
        return self.media if isinstance(self.media, Sticker) else None

    def _require_client(self) -> Any:
        if self._client is None:
            raise RuntimeError(
                "This Message isn't bound to a client. "
                "Methods only work on messages received from a dispatcher handler."
            )
        return self._client

    async def respond(self, text: str, *, parse_mode: ParseMode | str | None = None,
                      reply_markup: Any = None) -> "Message":
        """Send a new message to the same chat, without quoting."""
        client = self._require_client()
        return await client.send_message(
            self.chat_id, text, parse_mode=parse_mode, reply_markup=reply_markup,
        )

    async def reply(self, text: str, *, parse_mode: ParseMode | str | None = None,
                    reply_markup: Any = None) -> "Message":
        """Send a message that quotes this message."""
        client = self._require_client()
        return await client.send_message(
            self.chat_id, text, reply_to=self.id,
            parse_mode=parse_mode, reply_markup=reply_markup,
        )

    async def react(self, emoji: str) -> None:
        client = self._require_client()
        await client.send_reaction(self.chat_id, self.id, emoji)

    async def download(self, path: str, *, on_progress: Any = None, handle: Any = None,
                       quality: str = "original", cdn: bool = False) -> str:
        return await self._require_client().download_media(
            self.chat_id, self.id, path, on_progress=on_progress, handle=handle, quality=quality,
            cdn=cdn,
        )

    async def delete(self, revoke: bool = True) -> None:
        client = self._require_client()
        await client.delete_messages_in(self.chat_id, [self.id], revoke=revoke)

    async def edit(self, new_text: str, *, parse_mode: ParseMode | str | None = None) -> None:
        client = self._require_client()
        await client.edit_message(self.chat_id, self.id, new_text, parse_mode=parse_mode)

    async def pin(self, notify: bool = False) -> None:
        client = self._require_client()
        await client.pin_message(self.chat_id, self.id, notify=notify)

    async def forward_to(self, peer: Peer) -> None:
        client = self._require_client()
        await client.forward_messages(peer, self.chat_id, [self.id])

    async def get_sender(self) -> "User | None":
        client = self._require_client()
        if self.sender_id is None:
            return None
        return await client.get_user(self.sender_id)

    async def get_chat(self) -> "Chat | None":
        client = self._require_client()
        return await client.get_chat(self.chat_id)

    async def get_reply_message(self) -> "Message | None":
        client = self._require_client()
        if self.reply_to_message_id is None:
            return None
        return await client.get_message(self.chat_id, self.reply_to_message_id)

    async def reply_photo(self, path: str, caption: str = "", *,
                          parse_mode: ParseMode | str | None = None) -> "Message":
        client = self._require_client()
        return await client.send_photo(
            self.chat_id, path, caption, parse_mode=parse_mode, reply_to=self.id,
        )

    async def reply_document(self, path: str, caption: str = "",
                              mime_type: str | None = None, *,
                              parse_mode: ParseMode | str | None = None) -> "Message":
        client = self._require_client()
        return await client.send_document(
            self.chat_id, path, caption, mime_type, parse_mode=parse_mode, reply_to=self.id,
        )

    def __repr__(self) -> str:
        return f"Message(id={self.id}, text={self.text[:40]!r})"
