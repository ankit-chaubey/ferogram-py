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

"""Peer resolution and the entity cache."""

from __future__ import annotations

from typing import Any

from ..raw.resolve import resolve_peer as _resolve_peer_fn
from ..types import Chat, Message


class EntityMixin:
    async def _resolve_peer(self, peer: Any) -> dict:
        return await _resolve_peer_fn(self, peer)

    def _extract_sent_message(self, resp: dict, *, text: str = "",
                               peer_id: dict | None = None) -> Message:
        """Build a bound Message from a sendMessage/sendMedia RPC response.

        Telegram replies to these calls with either an Updates container
        (carrying the full message) or a slimmer updateShortSentMessage
        (id/date/media only, no echoed text/peer). Either way the caller
        gets back a real Message with .id, .reply(), etc. instead of a
        bare dict.
        """
        t = resp.get("_", "")
        if t in ("updates", "updatesCombined"):
            self._populate_cache(resp)
            for u in resp.get("updates") or []:
                if u.get("_") in ("updateNewMessage", "updateNewChannelMessage",
                                   "updateNewScheduledMessage"):
                    msg = Message.from_tl(u.get("message") or {})
                    msg._client = self
                    return msg
        if t != "updateShortSentMessage":
            self._log.warning("_extract_sent_message: unrecognised response type %r, constructing minimal Message", t)
        msg = Message.from_tl({
            "_": "message", "id": resp.get("id", 0), "message": text, "peer_id": peer_id or {},
            "date": resp.get("date", 0), "media": resp.get("media"),
            "entities": resp.get("entities"), "out": resp.get("out", True),
        })
        msg._client = self
        return msg

    def _extract_edited_message(self, resp: dict, message_id: int, text: str,
                                peer_id: dict | None = None) -> Message:
        """Build a bound Message from the answer to an edit request."""
        if isinstance(resp, dict) and resp.get("_") in ("updates", "updatesCombined"):
            self._populate_cache(resp)
            for u in resp.get("updates") or []:
                raw = u.get("message") or {}
                if u.get("_") in ("updateEditMessage", "updateEditChannelMessage") and raw.get("id") == message_id:
                    msg = Message.from_tl(raw)
                    msg._client = self
                    return msg
        self._log.warning("_extract_edited_message: no edit update in the response, constructing minimal Message")
        msg = Message.from_tl({"_": "message", "id": message_id, "message": text, "peer_id": peer_id or {}, "date": 0})
        msg._client = self
        return msg

    def _extract_sent_messages(self, resp: dict) -> list[Message]:
        """Build bound Messages from the answer to an album or other multi-message send."""
        if not isinstance(resp, dict) or resp.get("_") not in ("updates", "updatesCombined"):
            return []
        self._populate_cache(resp)
        out = []
        for u in resp.get("updates") or []:
            if u.get("_") in ("updateNewMessage", "updateNewChannelMessage", "updateNewScheduledMessage"):
                msg = Message.from_tl(u.get("message") or {})
                msg._client = self
                out.append(msg)
        return sorted(out, key=lambda m: m.id)

    def _chat_from_updates(self, result: Any) -> Chat | None:
        updates = result.get("updates") if isinstance(result, dict) else None
        data = updates if isinstance(updates, dict) else result
        if not isinstance(data, dict):
            return None
        self._populate_cache(data)
        chats = [c for c in data.get("chats") or [] if isinstance(c, dict) and not c.get("min")]
        chats.sort(key=lambda c: not c.get("_", "").startswith(("channel", "community")))
        return Chat.from_tl(chats[0]) if chats else None

    def _wrap_messages(self, result: Any) -> list[Message]:
        if not isinstance(result, dict):
            return []
        self._populate_cache(result)
        out = []
        for raw in result.get("messages") or []:
            if isinstance(raw, dict) and raw.get("_") != "messageEmpty":
                msg = Message.from_tl(raw)
                msg._client = self
                out.append(msg)
        return out

    def _populate_cache(self, obj: Any) -> None:
        if not isinstance(obj, dict):
            return
        for u in obj.get("users") or []:
            if not isinstance(u, dict):
                continue
            self._remember("user", u)
            if u.get("min"):
                continue
            uid = u.get("id")
            ah  = u.get("access_hash")
            if uid is not None and ah is not None:
                self._peer_cache.store_user(uid, ah)
        for ch in obj.get("chats") or []:
            self._remember(self._chat_kind(ch), ch)
            self._peer_cache.store_chat_entity(ch)

    @staticmethod
    def _chat_kind(ch: Any) -> str:
        t = ch.get("_", "") if isinstance(ch, dict) else ""
        return "channel" if t.startswith(("channel", "community")) else "chat"

    def _remember(self, kind: str, entity: dict) -> None:
        eid = entity.get("id")
        if eid is None:
            return
        store = self._entities
        old = store.get((kind, eid))
        if old is not None and entity.get("min") and not old.get("min"):
            return
        store[(kind, eid)] = entity
        if len(store) > 50_000:
            for key in list(store)[:5_000]:
                del store[key]
