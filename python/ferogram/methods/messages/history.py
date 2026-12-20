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

"""Reading, searching and iterating messages."""

from __future__ import annotations

from datetime import datetime
from typing import Any, AsyncIterator

from ...types import Message, Peer

# Names accepted by the `filter` argument of `iter_messages()` and `search_messages()`.
_MESSAGE_FILTERS = {
    "photo": "inputMessagesFilterPhotos",
    "video": "inputMessagesFilterVideo",
    "photo_video": "inputMessagesFilterPhotoVideo",
    "document": "inputMessagesFilterDocument",
    "url": "inputMessagesFilterUrl",
    "gif": "inputMessagesFilterGif",
    "voice": "inputMessagesFilterVoice",
    "music": "inputMessagesFilterMusic",
    "round_voice": "inputMessagesFilterRoundVoice",
    "round_video": "inputMessagesFilterRoundVideo",
    "mentions": "inputMessagesFilterMyMentions",
    "geo": "inputMessagesFilterGeo",
    "contacts": "inputMessagesFilterContacts",
    "pinned": "inputMessagesFilterPinned",
    "chat_photos": "inputMessagesFilterChatPhotos",
}


def _message_filter(value: str | dict | None) -> dict:
    if value is None:
        return {"_": "inputMessagesFilterEmpty"}
    if isinstance(value, dict):
        return value
    if value not in _MESSAGE_FILTERS:
        raise ValueError(f"unknown message filter {value!r}, use one of {sorted(_MESSAGE_FILTERS)}")
    return {"_": _MESSAGE_FILTERS[value]}


def _unix(value: datetime | int | None) -> int:
    if value is None:
        return 0
    return int(value.timestamp()) if isinstance(value, datetime) else int(value)


class MessageHistoryMethods:
    """Reading, searching and iterating message history."""
    async def get_messages_by_id(self, peer: Peer, message_ids: list[int]) -> list[Message]:
        """Fetch messages from one chat by ID.

        Returns the messages that exist. IDs that were deleted or never existed are
        left out of the list.
        """
        input_peer = await self._resolve_peer(peer)
        ids = [{"_": "inputMessageID", "id": mid} for mid in message_ids]
        if input_peer.get("_") == "inputPeerChannel":
            req = {"_": "channels.getMessages", "channel": input_peer, "id": ids}
        else:
            req = {"_": "messages.getMessages", "id": ids}
        return self._wrap_messages(await self._rpc(req))

    async def get_media_group(self, peer: Peer, msg_id: int) -> list[Message]:
        """Return every message of the album that `msg_id` belongs to, oldest first.

        Pass any one message of the album. A message that is not part of an album
        returns a list with just that message. Raises `ValueError` if the message
        does not exist. The other messages are looked up in the 20 IDs on each side,
        which covers an album of 10 even when other messages arrived in between.
        """
        seeds = await self.get_messages_by_id(peer, [msg_id])
        if not seeds:
            raise ValueError(f"Message {msg_id} not found")
        seed = seeds[0]
        if not seed.grouped_id:
            return [seed]
        ids = list(range(max(1, msg_id - 20), msg_id + 21))
        group = [m for m in await self.get_messages_by_id(peer, ids) if m.grouped_id == seed.grouped_id]
        return sorted(group, key=lambda m: m.id)

    async def get_message(self, peer: Peer, msg_id: int) -> Message | None:
        """Fetch one message by ID, or None if it doesn't exist."""
        found = await self.get_messages_by_id(peer, [msg_id])
        return found[0] if found else None

    async def get_message_history(self, peer: Peer, limit: int = 100, offset_id: int = 0) -> list[Message]:
        """Fetch up to `limit` messages from a chat, newest first.

        `offset_id=0` starts from the latest message. To continue, pass the ID of
        the oldest message you already have and you get the ones before it. For
        long histories `iter_messages()` is easier.
        """
        input_peer = await self._resolve_peer(peer)
        out: list[Message] = []
        cur = offset_id
        while len(out) < limit:
            batch = min(100, limit - len(out))
            result = await self._rpc({
                "_": "messages.getHistory",
                "peer": input_peer,
                "offset_id": cur,
                "offset_date": 0,
                "add_offset": 0,
                "limit": batch,
                "max_id": 0,
                "min_id": 0,
                "hash": 0,
            })
            page = self._wrap_messages(result)
            out.extend(page)
            cur = page[-1].id if page else 0
            if len(page) < batch or not cur:
                break
        return out

    async def search_messages(self, peer: Peer, query: str = "", limit: int | None = 100,
                              **options: Any) -> list[Message]:
        """Search one chat and return up to `limit` messages, newest first.

        This is `iter_messages()` collected into a list: `query` is its `search`
        argument and every other keyword argument is passed on, for example
        `from_user=` and `filter="photo"`. Use `search_global()` to search all chats.
        """
        return [m async for m in self.iter_messages(peer, limit, search=query, **options)]

    async def search_global(self, query: str, limit: int = 100, *,
                            filter: str | dict | None = None) -> list[Message]:
        """Search all of your chats for `query` and return up to `limit` messages.

        `filter` limits the results to one kind of message, with the same names as
        in `iter_messages()`. Results are fetched in pages of up to 100 messages.
        """
        tl_filter = _message_filter(filter)
        out: list[Message] = []
        rate = 0
        offset_peer: dict = {"_": "inputPeerEmpty"}
        offset_id = 0
        while len(out) < limit:
            batch = min(100, limit - len(out))
            result = await self._rpc({
                "_": "messages.searchGlobal",
                "q": query,
                "filter": tl_filter,
                "min_date": 0,
                "max_date": 0,
                "offset_rate": rate,
                "offset_peer": offset_peer,
                "offset_id": offset_id,
                "limit": batch,
            })
            page = self._wrap_messages(result)
            out.extend(page)
            if len(page) < batch:
                break
            last = page[-1]
            next_rate = result.get("next_rate")
            rate = next_rate if next_rate is not None else last.date
            offset_id = last.id
            pid = last.chat_id
            if not pid:
                break
            try:
                offset_peer = await self._resolve_peer(pid)
            except Exception:
                break
        return out

    async def get_pinned_message(self, peer: Peer) -> Message | None:
        """Return a pinned message of the chat (the newest one by message ID), or None
        if nothing is pinned."""
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "messages.search",
            "peer": input_peer,
            "q": "",
            "filter": {"_": "inputMessagesFilterPinned"},
            "min_date": 0, "max_date": 0, "offset_id": 0, "add_offset": 0,
            "limit": 1, "max_id": 0, "min_id": 0, "hash": 0,
        })
        msgs = self._wrap_messages(result)
        return msgs[0] if msgs else None

    async def get_scheduled_messages(self, peer: Peer) -> list[Message]:
        """Return the messages scheduled for later in a chat."""
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({"_": "messages.getScheduledHistory", "peer": input_peer, "hash": 0})
        return self._wrap_messages(result)

    async def translate_messages(self, peer: Peer, msg_ids: list[int], to_lang: str) -> list[str]:
        """Translate messages into another language.

        `msg_ids` are message IDs in `peer` and `to_lang` is the target language code,
        for example `"en"`. Returns one translated text per message.
        """
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "messages.translateText",
            "peer": input_peer,
            "id": msg_ids,
            "to_lang": to_lang,
        })
        return [r.get("text", "") for r in (result.get("result") or [])]

    async def get_reply_to_message(self, peer: Peer, msg_id: int) -> Message | None:
        """Return the message that `msg_id` is a reply to.

        Returns None if `msg_id` doesn't exist, is not a reply, or the replied message
        can't be fetched.
        """
        msg = await self.get_message(peer, msg_id)
        if msg is None or msg.reply_to_message_id is None:
            return None
        return await self.get_message(peer, msg.reply_to_message_id)

    async def get_discussion_message(self, peer: Peer, msg_id: int) -> tuple[list[Message], int, int, int]:
        """Return the discussion thread of a channel post.

        Returns a tuple of the thread's messages, the unread count, the max message ID
        and the read inbox max ID. Use the post's ID from the channel as `msg_id`.
        """
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({"_": "messages.getDiscussionMessage", "peer": input_peer, "msg_id": msg_id})
        msgs = self._wrap_messages(result)
        return msgs, result.get("unread_count", 0), result.get("max_id", 0), result.get("read_inbox_max_id", 0)

    async def get_web_page_preview(self, text: str) -> str | None:
        """Return the URL of the link preview Telegram would build for `text`.

        Returns None if the text has no link that gets a preview.
        """
        result = await self._rpc({"_": "messages.getWebPagePreview", "message": text})
        if isinstance(result, dict) and result.get("_") == "messageMediaWebPage":
            page = result.get("webpage", {})
            return page.get("url") if isinstance(page, dict) else None
        return None

    async def iter_messages(self, peer: Peer, limit: int | None = None, *,
                            offset_id: int = 0, offset_date: datetime | int | None = None,
                            min_id: int = 0, max_id: int = 0, search: str = "",
                            from_user: Peer | None = None, filter: str | dict | None = None,
                            reply_to: int | Message | None = None, reverse: bool = False,
                            ids: int | list[int] | None = None) -> AsyncIterator[Message]:
        """Iterate over the messages of a chat as an async generator::

            async for message in app.iter_messages("me", limit=500):
                print(message.text)

            async for message in app.iter_messages(chat, search="invoice", from_user="@bob"):
                ...

            async for message in app.iter_messages(chat, filter="photo", reverse=True):
                ...

        Newest first by default. `limit=None` goes through the whole chat.

        * `offset_id` starts after that message ID and `offset_date` (a `datetime`
          or Unix timestamp) starts at that date.
        * `min_id` and `max_id` only return messages with an ID above `min_id` and
          below `max_id`.
        * `search` only returns messages that contain the text, `from_user` only
          those sent by that user, and `filter` only one kind of message: `"photo"`,
          `"video"`, `"photo_video"`, `"document"`, `"url"`, `"gif"`, `"voice"`,
          `"music"`, `"round_voice"`, `"round_video"`, `"mentions"`, `"geo"`,
          `"contacts"`, `"pinned"` or `"chat_photos"`. A raw TL filter dict also works.
        * `reply_to` is the ID of a post or topic message and returns only the
          replies in its thread, which is how comments on a channel post are read.
        * `reverse=True` goes from the oldest message to the newest.
        * `ids` is one message ID or a list of them and returns exactly those
          messages. IDs that do not exist are skipped. The other arguments are
          ignored then.
        """
        if ids is not None:
            wanted = [ids] if isinstance(ids, int) else list(ids)
            for i in range(0, len(wanted), 100):
                for message in await self.get_messages_by_id(peer, wanted[i:i + 100]):
                    yield message
            return
        input_peer = await self._resolve_peer(peer)
        from_peer = await self._resolve_peer(from_user) if from_user is not None else None
        tl_filter = _message_filter(filter)
        searching = bool(search) or from_peer is not None or reply_to is not None or filter is not None
        date = _unix(offset_date)
        remaining = limit
        cursor = max(offset_id, min_id, 1) if reverse else offset_id
        last_id = 0
        first = True
        while True:
            size = 100 if remaining is None else min(100, remaining)
            if size <= 0:
                return
            if searching:
                req: dict = {
                    "_": "messages.search", "peer": input_peer, "q": search, "filter": tl_filter,
                    "min_date": date if reverse else 0, "max_date": 0 if reverse else date,
                    "offset_id": cursor, "add_offset": -size if reverse else 0, "limit": size,
                    "max_id": max_id, "min_id": min_id, "hash": 0,
                }
                if from_peer is not None:
                    req["from_id"] = from_peer
                if reply_to is not None:
                    req["top_msg_id"] = getattr(reply_to, "id", reply_to)
            else:
                req = {
                    "_": "messages.getHistory", "peer": input_peer, "offset_id": cursor,
                    "offset_date": date if first else 0,
                    "add_offset": -size if reverse else 0, "limit": size,
                    "max_id": max_id, "min_id": min_id, "hash": 0,
                }
            first = False
            page = self._wrap_messages(await self._rpc(req))
            fetched = len(page)
            if reverse:
                page = [m for m in sorted(page, key=lambda m: m.id) if m.id > last_id]
                if page:
                    last_id = page[-1].id
                    cursor = last_id
            elif page:
                cursor = page[-1].id
            if limit is not None:
                page = page[:remaining]
            for message in page:
                yield message
            if remaining is not None:
                remaining -= len(page)
            if not page or fetched < size:
                return
