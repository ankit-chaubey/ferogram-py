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


from ...types._util import _peer_to_id


class MessageHistoryMethods:
    async def get_messages_by_id(self, peer: str, message_ids: list[int]) -> list[dict]:
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "channels.getMessages",
            "channel": input_peer,
            "id": [{"_": "inputMessageID", "id": mid} for mid in message_ids],
        })
        return result.get("messages", []) if isinstance(result, dict) else []

    async def get_message(self, peer: str, msg_id: int) -> dict | None:
        msgs = await self.get_messages_by_id(peer, [msg_id])
        return msgs[0] if msgs else None

    async def get_message_history(self, peer: str, limit: int = 100, offset_id: int = 0) -> list[dict]:
        input_peer = await self._resolve_peer(peer)
        out: list[dict] = []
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
            page = result.get("messages", []) if isinstance(result, dict) else []
            out.extend(page)
            cur = page[-1].get("id", 0) if page else 0
            if len(page) < batch or not cur:
                break
        return out

    async def search_messages(self, peer: str, query: str, limit: int = 100) -> list[dict]:
        input_peer = await self._resolve_peer(peer)
        out: list[dict] = []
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
            page = result.get("messages", []) if isinstance(result, dict) else []
            out.extend(page)
            cur = page[-1].get("id", 0) if page else 0
            if len(page) < batch or not cur:
                break
        return out

    async def search_global(self, query: str, limit: int = 100) -> list[dict]:
        out: list[dict] = []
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
            page = result.get("messages", []) if isinstance(result, dict) else []
            out.extend(page)
            if len(page) < batch:
                break
            last = page[-1]
            next_rate = result.get("next_rate")
            rate = next_rate if next_rate is not None else last.get("date", 0)
            offset_id = last.get("id", 0)
            pid = _peer_to_id(last.get("peer_id"))
            if not pid:
                break
            try:
                offset_peer = await self._resolve_peer(pid)
            except Exception:
                break
        return out

    async def get_pinned_message(self, peer: str) -> dict | None:
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "messages.search",
            "peer": input_peer,
            "q": "",
            "filter": {"_": "inputMessagesFilterPinned"},
            "min_date": 0, "max_date": 0, "offset_id": 0, "add_offset": 0,
            "limit": 1, "max_id": 0, "min_id": 0, "hash": 0,
        })
        msgs = result.get("messages", []) if isinstance(result, dict) else []
        return msgs[0] if msgs else None

    async def get_scheduled_messages(self, peer: str) -> list[dict]:
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({"_": "messages.getScheduledHistory", "peer": input_peer, "hash": 0})
        return result.get("messages", []) if isinstance(result, dict) else []

    async def translate_messages(self, peer: str, msg_ids: list[int], to_lang: str) -> list[str]:
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "messages.translateText",
            "peer": input_peer,
            "id": msg_ids,
            "to_lang": to_lang,
        })
        return [r.get("text", "") for r in (result.get("result") or [])]

    async def get_reply_to_message(self, peer: str, msg_id: int) -> dict | None:
        msg = await self.get_message(peer, msg_id)
        if not msg:
            return None
        reply_to = msg.get("reply_to", {})
        reply_id = reply_to.get("reply_to_msg_id") if isinstance(reply_to, dict) else None
        if reply_id is None:
            return None
        return await self.get_message(peer, reply_id)

    async def get_discussion_message(self, peer: str, msg_id: int) -> tuple[list[dict], int, int, int]:
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({"_": "messages.getDiscussionMessage", "peer": input_peer, "msg_id": msg_id})
        msgs = result.get("messages", [])
        return msgs, result.get("unread_count", 0), result.get("max_id", 0), result.get("read_inbox_max_id", 0)

    async def get_web_page_preview(self, text: str) -> str | None:
        result = await self._rpc({"_": "messages.getWebPagePreview", "message": text})
        if isinstance(result, dict) and result.get("_") == "messageMediaWebPage":
            page = result.get("webpage", {})
            return page.get("url") if isinstance(page, dict) else None
        return None

    async def iter_messages(self, peer: str, *, limit: int | None = None, offset_id: int = 0):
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
            cur_offset = msgs[-1].get("id", 0)
