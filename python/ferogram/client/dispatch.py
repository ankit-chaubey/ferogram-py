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

"""Update queue, routing and dispatch to handlers."""

from __future__ import annotations

import asyncio
import inspect
from typing import Any

from .._internal import (
    ContinuePropagation, StopPropagation,
)
from ..filters import passes as _passes
from ..raw import tl as _tl
from ..raw.generated._tl_schema import _SCHEMA_BY_CID
from ..updates import wrap_update


class DispatchMixin:
    # Update-type routing, split into three buckets: the two that need
    # unwrapping ("message" lives inside the update, or falls back to the
    # update itself for short forms) and everything else, which is a plain
    # 1:1 type->event_type mapping. _route_update runs on every incoming
    # update, so this trades ~15 sequential string comparisons for a couple
    # of set/dict lookups.
    _MESSAGE_WRAP_TYPES = frozenset((
        "updateNewMessage", "updateNewChannelMessage",
        "updateNewScheduledMessage", "updateShortMessage", "updateShortChatMessage",
    ))

    _EDITED_WRAP_TYPES = frozenset(("updateEditMessage", "updateEditChannelMessage"))

    _SIMPLE_ROUTE_MAP = {
        "updateDeleteMessages":        "message_deleted",
        "updateDeleteChannelMessages": "message_deleted",
        "updateBotCallbackQuery":      "callback_query",
        "updateInlineBotCallbackQuery": "callback_query",
        "updateBotInlineQuery":        "inline_query",
        "updateBotInlineSend":         "inline_send",
        "updateUserStatus":            "user_status",
        "updateUserTyping":            "chat_action",
        "updateChatUserTyping":        "chat_action",
        "updateChannelUserTyping":     "chat_action",
        "updateChannelParticipant":    "participant_update",
        "updateBotChatInviteRequester": "join_request",
        "updateMessageReactions":      "message_reaction",
        "updateBotMessageReaction":    "message_reaction",
        "updateBotMessageReactions":   "message_reaction",
        "updateMessagePoll":           "poll_vote",
        "updateBotStopped":            "bot_stopped",
        "updateBotShippingQuery":      "shipping_query",
        "updateBotPrecheckoutQuery":   "pre_checkout_query",
        "updateBotChatBoost":          "chat_boost",
    }

    async def _dispatch(self, event_type: str, update: Any) -> None:
        groups = self._handler_groups_sorted.get(event_type)
        if groups is None:
            groups = sorted(self._handlers.get(event_type, {}).keys())
            self._handler_groups_sorted[event_type] = groups
        for g in groups:
            for func, fltrs in self._handlers[event_type][g]:
                if not await _passes(fltrs, update):
                    continue
                try:
                    result = func(self, update)
                    if inspect.isawaitable(result):
                        await result
                except StopPropagation:
                    return
                except ContinuePropagation:
                    continue
                except Exception as exc:
                    self._log.error("handler error in %s: %s", event_type, exc, exc_info=True)
                break

    async def _enqueue_update(self, item: tuple) -> None:
        """Put an update on the dispatch queue, honoring `update_overflow`.

        - "drop_oldest" (default): when full, evict the queue's oldest item
          to make room for the incoming one (mirrors the Rust core's default
          `OverflowStrategy::DropOldest`).
        - "drop_newest": when full, drop the incoming item and keep the
          queue as-is.
        - None: block until there's room - never drops an update. Opt-in
          only; not the default, since an unbounded stall here can back up
          the whole update pipeline.
        """
        if self.update_overflow is None:
            await self._update_queue.put(item)
            return
        try:
            self._update_queue.put_nowait(item)
        except asyncio.QueueFull:
            if self.update_overflow == "drop_oldest":
                try:
                    self._update_queue.get_nowait()
                    self._update_queue.task_done()
                except asyncio.QueueEmpty:
                    pass
                self._update_queue.put_nowait(item)
                self._note_dropped()
            elif self.update_overflow == "drop_newest":
                self._note_dropped()
            else:
                raise ValueError(
                    f"unknown update_overflow {self.update_overflow!r}; "
                    "expected None, 'drop_oldest', or 'drop_newest'"
                )

    def _note_dropped(self) -> None:
        self._dropped_updates += 1
        n = self._dropped_updates
        if n == 1 or n % 100 == 0:
            self._log.warning(
                "update queue full, %d update(s) dropped so far; raise update_queue_capacity "
                "or workers, or set update_overflow=None to apply backpressure", n,
            )

    async def _worker(self) -> None:
        while True:
            item = await self._update_queue.get()
            try:
                if item is None:
                    return
                event_type, update = item
                await self._dispatch(event_type, update)
            except Exception as exc:
                self._log.error("worker error: %s", exc, exc_info=True)
            finally:
                self._update_queue.task_done()

    @staticmethod
    def _message_of(upd: dict) -> dict:
        msg = upd.get("message")
        if isinstance(msg, dict):
            return msg
        t = upd.get("_")
        if t == "updateShortMessage":
            peer = {"_": "peerUser", "user_id": upd.get("user_id", 0)}
            sender = peer
        elif t == "updateShortChatMessage":
            peer = {"_": "peerChat", "chat_id": upd.get("chat_id", 0)}
            sender = {"_": "peerUser", "user_id": upd.get("from_id", 0)}
        else:
            return upd
        out = bool(upd.get("out"))
        return {
            "_": "message", "out": out, "id": upd.get("id", 0), "peer_id": peer,
            "from_id": None if out and t == "updateShortMessage" else sender,
            "date": upd.get("date", 0), "message": msg or "",
            "entities": upd.get("entities"), "fwd_from": upd.get("fwd_from"),
            "reply_to": upd.get("reply_to"), "via_bot_id": upd.get("via_bot_id"),
        }

    def _event_type_of_cid(self, cid: int) -> str:
        et = self._event_by_cid.get(cid)
        if et is None:
            entry = _SCHEMA_BY_CID.get(cid)
            name = entry[0] if entry else ""
            if name in self._MESSAGE_WRAP_TYPES:
                et = "message"
            elif name in self._EDITED_WRAP_TYPES:
                et = "edited_message"
            else:
                et = self._SIMPLE_ROUTE_MAP.get(name, "raw_update")
            self._event_by_cid[cid] = et
        return et

    def _wants(self, event_type: str) -> bool:
        groups = self._handlers.get(event_type)
        return bool(groups) and any(groups.values())

    def _route_update(self, upd: dict) -> tuple[str, Any] | None:
        t = upd.get("_", "")
        if t in self._MESSAGE_WRAP_TYPES:
            return ("message", self._message_of(upd))
        if t in self._EDITED_WRAP_TYPES:
            return ("edited_message", self._message_of(upd))
        event_type = self._SIMPLE_ROUTE_MAP.get(t)
        if event_type is not None:
            return (event_type, upd)
        # everything else goes to raw_update
        return ("raw_update", upd)

    async def _dispatch_raw_batch(
        self, updates_b: list[bytes], users_b: list[bytes], chats_b: list[bytes],
    ) -> None:
        """Deserialize a `(updates, users, chats)` batch of individually
        TL-serialized items (as returned by `MessageBox.apply_difference`,
        `apply_channel_difference`, or `process_raw`) and route/enqueue each
        update exactly like the old dict-based diff path did.
        """
        if users_b or chats_b:
            seen = self._seen_entities
            fresh_users = [b for b in users_b if b not in seen]
            fresh_chats = [b for b in chats_b if b not in seen]
            if fresh_users or fresh_chats:
                try:
                    self._populate_cache({
                        "users": [_tl.deserialize(b, _SCHEMA_BY_CID) for b in fresh_users],
                        "chats": [_tl.deserialize(b, _SCHEMA_BY_CID) for b in fresh_chats],
                    })
                    if len(seen) > 20000:
                        seen.clear()
                    seen.update(fresh_users)
                    seen.update(fresh_chats)
                except Exception as exc:
                    self._log.warning("could not cache users/chats from update batch: %s", exc)
        for b in updates_b:
            try:
                if not self._wants(self._event_type_of_cid(_tl._u32(b, 0)[0])):
                    continue
                upd = _tl.deserialize(b, _SCHEMA_BY_CID)
                routed = self._route_update(upd)
                if routed is None:
                    continue
                event_type, event = routed
                wrapped = wrap_update(event_type, event)
                if event_type in ("message", "edited_message"):
                    entity = wrapped.message
                else:
                    entity = wrapped
                if hasattr(entity, "_client"):
                    entity._client = self
            except Exception as exc:
                self._log.warning("skipping undecodable update: %s", exc, exc_info=True)
                continue
            await self._enqueue_update((event_type, entity))
