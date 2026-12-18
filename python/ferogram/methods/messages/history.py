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

from ...types import Message, Peer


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

    async def search_messages(self, peer: Peer, query: str, limit: int = 100) -> list[Message]:
        """Search one chat for `query` and return up to `limit` messages, newest first.

        Use `search_global()` to search all chats.
        """
        input_peer = await self._resolve_peer(peer)
        out: list[Message] = []
        cur = 0
        while len(out) < limit:
            batch = min(100, limit - len(out))
            result = await self._rpc({
                "_": "messages.search",
                "peer": input_peer,
                "q": query,
                "filter": {"_": "inputMessagesFilterEmpty"},
                "min_date": 0,
                "max_date": 0,
                "offset_id": cur,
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

    async def search_global(self, query: str, limit: int = 100) -> list[Message]:
        """Search all of your chats for `query` and return up to `limit` messages.

        Results are fetched in pages of up to 100 messages.
        """
        out: list[Message] = []
        rate = 0
        offset_peer: dict = {"_": "inputPeerEmpty"}
        offset_id = 0
        while len(out) < limit:
            batch = min(100, limit - len(out))
            result = await self._rpc({
                "_": "messages.searchGlobal",
                "q": query,
                "filter": {"_": "inputMessagesFilterEmpty"},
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

    async def iter_messages(self, peer: Peer, *, limit: int | None = None, offset_id: int = 0):
        """Iterate over a chat's history, newest first, as an async generator::

            async for message in app.iter_messages("me", limit=500):
                print(message.text)

        `limit=None` goes all the way back to the first message. `offset_id` starts
        after that message ID instead of at the latest one.
        """
        remaining = limit
        cur_offset = offset_id
        batch = 100
        while True:
            chunk_size = batch if remaining is None else min(batch, remaining)
            if chunk_size <= 0:
                return
            msgs = await self.get_message_history(peer, chunk_size, cur_offset)
            if not msgs:
                return
            for m in msgs:
                yield m
            if remaining is not None:
                remaining -= len(msgs)
                if remaining <= 0:
                    return
            if len(msgs) < chunk_size:
                return
            cur_offset = msgs[-1].id
