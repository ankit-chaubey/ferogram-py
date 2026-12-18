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


"""Chat and channel lifecycle, settings, forums, photos and statistics."""

from __future__ import annotations

from typing import Any

from .._internal import _as_input_channel
from .._wire import _rand_i64
from ..types import (
    BroadcastStats,
    Chat,
    ForumTopic,
    MegagroupStats,
    Peer,
)
from ..types import Chat as _Chat
from .chat_photos import ChatPhotoMethods


class ChatMethods(ChatPhotoMethods):
    """Chat and channel lifecycle, settings, forums, photos and statistics."""

    async def get_chat(self, peer: Peer) -> "Chat | None":
        """Fetch a group, channel or user as a `Chat`.

        Returns None if Telegram doesn't return it. For richer data such as the
        description and member counts use `get_chat_full()`.
        """
        input_peer = await self._resolve_peer(peer)
        t = input_peer.get("_", "")
        if t == "inputPeerChat":
            result = await self._rpc({
                "_": "messages.getChats",
                "id": [input_peer["chat_id"]],
            })
            chats = result.get("chats") or [] if isinstance(result, dict) else []
            return _Chat.from_tl(chats[0]) if chats else None
        if t == "inputPeerChannel":
            result = await self._rpc({
                "_": "channels.getChannels",
                "id": [{
                    "_": "inputChannel",
                    "channel_id": input_peer["channel_id"],
                    "access_hash": input_peer.get("access_hash", 0),
                }],
            })
            chats = result.get("chats") or [] if isinstance(result, dict) else []
            return _Chat.from_tl(chats[0]) if chats else None
        if t == "inputPeerUser":
            users = await self.get_users_by_id([input_peer["user_id"]])
            raw = users[0] if users else None
            if not raw:
                return None
            return _Chat.from_tl(raw)
        return None

    async def join_chat(self, peer: str) -> _Chat | None:
        """Join a chat, channel or community by username or invite link and return it.

        Returns None when Telegram answers with `chatInviteJoinResultWebView`.
        """
        if peer.startswith("+") or "/+" in peer:
            link = peer.split("/+")[-1] if "/+" in peer else peer[1:]
            return self._chat_from_updates(await self._rpc({"_": "messages.importChatInvite", "hash": link}))
        channel = await self._resolve_peer(peer)
        result = await self._rpc({"_": "channels.joinChannel", "channel": channel})
        if isinstance(result, dict) and result.get("_") == "messages.chatInviteJoinResultWebView":
            return None
        return self._chat_from_updates(result) or await self.get_chat(peer)

    async def leave_chat(self, peer: Peer) -> None:
        """Leave a group, supergroup or channel."""
        input_peer = await self._resolve_peer(peer)
        t = input_peer.get("_", "")
        if "Channel" in t:
            await self._rpc({"_": "channels.leaveChannel", "channel": input_peer})
        else:
            me = await self.get_me()  # noqa: F841
            await self._rpc({"_": "messages.deleteChatUser", "chat_id": input_peer.get("chat_id", 0), "user_id": {"_": "inputUserSelf"}})

    async def get_online_count(self, peer: Peer) -> int:
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({"_": "messages.getOnlines", "peer": input_peer})
        return result.get("onlines", 0) if isinstance(result, dict) else 0

    def _created_chat(self, result: Any) -> _Chat:
        found = self._chat_from_updates(result)
        if found is None:
            raise RuntimeError("Telegram did not return the chat")
        return found

    async def create_group(self, title: str, user_ids: list[int]) -> _Chat:
        result = await self._rpc({"_": "messages.createChat", "users": user_ids, "title": title})
        return self._created_chat(result)

    async def create_channel(self, title: str, about: str = "", broadcast: bool = True) -> _Chat:
        result = await self._rpc({
            "_": "channels.createChannel",
            "title": title,
            "about": about,
            "broadcast": broadcast,
            "megagroup": not broadcast,
        })
        return self._created_chat(result)

    async def delete_channel(self, peer: Peer) -> None:
        channel = await self._resolve_peer(peer)
        await self._rpc({"_": "channels.deleteChannel", "channel": channel})

    async def delete_chat(self, chat_id: int) -> None:
        await self._rpc({"_": "messages.deleteChat", "chat_id": chat_id})

    async def edit_chat_title(self, peer: Peer, title: str) -> None:
        input_peer = await self._resolve_peer(peer)
        t = input_peer.get("_", "")
        if "Channel" in t:
            await self._rpc({"_": "channels.editTitle", "channel": input_peer, "title": title})
        else:
            await self._rpc({"_": "messages.editChatTitle", "chat_id": input_peer.get("chat_id", 0), "title": title})

    async def edit_chat_about(self, peer: Peer, about: str) -> None:
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.editChatAbout", "peer": input_peer, "about": about})

    async def set_history_ttl(self, peer: Peer, period: int) -> None:
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.setHistoryTTL", "peer": input_peer, "period": period})

    async def migrate_chat(self, chat_id: int) -> _Chat:
        result = await self._rpc({"_": "messages.migrateChat", "chat_id": chat_id})
        return self._created_chat(result)

    async def set_chat_reactions(self, peer: Peer, reactions: str) -> None:
        input_peer = await self._resolve_peer(peer)
        if reactions == "all":
            allowed = {"_": "chatReactionsAll"}
        elif reactions == "none":
            allowed = {"_": "chatReactionsNone"}
        else:
            emojis = [e.strip() for e in reactions.split(",") if e.strip()]
            allowed = {"_": "chatReactionsSome", "reactions": [{"_": "reactionEmoji", "emoticon": e} for e in emojis]}
        await self._rpc({"_": "messages.setChatAvailableReactions", "peer": input_peer, "available_reactions": allowed})

    async def toggle_forum(self, peer: Peer, enabled: bool, tabs: bool = False, sidebar: bool = False) -> None:
        input_peer = await self._resolve_peer(peer)
        await self._rpc({
            "_": "channels.toggleForum",
            "channel": _as_input_channel(input_peer, "toggle_forum"),
            "enabled": enabled,
            "tabs": tabs,
            "sidebar": sidebar,
        })

    async def get_forum_topics(self, peer: Peer, limit: int = 100) -> list[ForumTopic]:
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "messages.getForumTopics",
            "peer": input_peer,
            "offset_date": 0,
            "offset_id": 0,
            "offset_topic": 0,
            "limit": limit,
        })
        topics = result.get("topics", []) if isinstance(result, dict) else []
        return [ForumTopic.from_tl(t) for t in topics if isinstance(t, dict)]

    async def create_forum_topic(self, peer: Peer, title: str,
                                  icon_color: int | None = None,
                                  icon_emoji_id: int | None = None) -> None:
        input_peer = await self._resolve_peer(peer)
        req: dict = {
            "_": "messages.createForumTopic",
            "peer": input_peer,
            "title": title,
            "random_id": (_rand_i64() & 0x7FFFFFFFFFFFFFFF),
        }
        if icon_color is not None:
            req["icon_color"] = icon_color
        if icon_emoji_id is not None:
            req["icon_emoji_id"] = icon_emoji_id
        await self._rpc(req)

    async def edit_forum_topic(self, peer: Peer, topic_id: int,
                                title: str | None = None,
                                closed: bool | None = None,
                                hidden: bool | None = None) -> None:
        input_peer = await self._resolve_peer(peer)
        req: dict = {"_": "messages.editForumTopic", "peer": input_peer, "topic_id": topic_id}
        if title is not None:
            req["title"] = title
        if closed is not None:
            req["closed"] = closed
        if hidden is not None:
            req["hidden"] = hidden
        await self._rpc(req)

    async def delete_forum_topic_history(self, peer: Peer, top_msg_id: int) -> None:
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.deleteTopicHistory", "peer": input_peer, "top_msg_id": top_msg_id})


    async def get_broadcast_stats(self, peer: Peer, dark: bool = False) -> BroadcastStats:
        channel = await self._resolve_peer(peer)
        result = await self._rpc({"_": "stats.getBroadcastStats", "channel": channel, "dark": dark})
        return BroadcastStats.from_tl(result if isinstance(result, dict) else {})

    async def get_megagroup_stats(self, peer: Peer, dark: bool = False) -> MegagroupStats:
        channel = await self._resolve_peer(peer)
        result = await self._rpc({"_": "stats.getMegagroupStats", "channel": channel, "dark": dark})
        return MegagroupStats.from_tl(result if isinstance(result, dict) else {})

    async def get_chat_full(self, peer: Peer) -> tuple[int, str, int | None]:
        input_peer = await self._resolve_peer(peer)
        t = input_peer.get("_", "")
        if "Channel" in t:
            result = await self._rpc({"_": "channels.getFullChannel", "channel": input_peer})
        else:
            result = await self._rpc({"_": "messages.getFullChat", "chat_id": input_peer.get("chat_id", 0)})
        full = result.get("full_chat", {}) if isinstance(result, dict) else {}
        return full.get("id", 0), full.get("about", ""), full.get("participants_count")
