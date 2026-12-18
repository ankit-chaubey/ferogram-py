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

"""Pins, read state, reactions and drafts."""

from __future__ import annotations

from ...types import Peer


class MessageStateMethods:
    """Pins, read state, reactions and drafts."""
    async def pin_message(self, peer: Peer, message_id: int, *, notify: bool = False) -> None:
        """Pin a message. Members are not notified unless `notify=True`."""
        input_peer = await self._resolve_peer(peer)
        await self._rpc({
            "_": "messages.updatePinnedMessage",
            "peer": input_peer,
            "id": message_id,
            "silent": not notify,
        })

    async def unpin_message(self, peer: Peer, message_id: int) -> None:
        """Unpin one message."""
        input_peer = await self._resolve_peer(peer)
        await self._rpc({
            "_": "messages.updatePinnedMessage",
            "peer": input_peer,
            "id": message_id,
            "unpin": True,
        })

    async def unpin_all_messages(self, peer: Peer) -> None:
        """Unpin every pinned message in a chat."""
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.unpinAllMessages", "peer": input_peer})

    async def mark_as_read(self, peer: Peer) -> None:
        """Mark everything in a chat as read."""
        await self.mark_dialog_read(peer)

    async def mark_dialog_read(self, peer: Peer) -> None:
        """Mark everything in a chat as read.

        `mark_as_read()` calls this, and both do the same thing.
        """
        input_peer = await self._resolve_peer(peer)
        if input_peer.get("_") == "inputPeerChannel":
            await self._rpc({"_": "channels.readHistory", "channel": input_peer, "max_id": 0})
            return
        await self._rpc({"_": "messages.readHistory", "peer": input_peer, "max_id": 0})

    async def clear_mentions(self, peer: Peer) -> None:
        """Mark all unread mentions of you in a chat as read."""
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.readMentions", "peer": input_peer})

    async def send_reaction(self, peer: Peer, message_id: int, emoji: str) -> None:
        """React to a message with an emoji, for example `"👍"`."""
        input_peer = await self._resolve_peer(peer)
        await self._rpc({
            "_": "messages.sendReaction",
            "peer": input_peer,
            "msg_id": message_id,
            "reaction": [{"_": "reactionEmoji", "emoticon": emoji}],
        })

    async def read_reactions(self, peer: Peer) -> None:
        """Mark all unread reactions to your messages in a chat as read."""
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.readReactions", "peer": input_peer})

    async def clear_recent_reactions(self) -> None:
        """Clear the list of recently used reactions of your account."""
        await self._rpc({"_": "messages.clearRecentReactions"})

    async def get_reaction_list(self, peer: Peer, msg_id: int, limit: int = 100) -> list[tuple[int, str]]:
        """Return who reacted to a message, up to `limit` entries.

        Each entry is a `(peer_id, emoji)` tuple. `emoji` is an empty string for
        reactions that are not a plain emoji, such as custom emoji.
        """
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "messages.getMessageReactionsList",
            "peer": input_peer,
            "id": msg_id,
            "limit": limit,
        })
        reactions = result.get("reactions", []) if isinstance(result, dict) else []
        out = []
        for r in reactions:
            peer_id = r.get("peer_id", r.get("user_id", 0))
            emoji = ""
            reaction = r.get("reaction", {})
            if isinstance(reaction, dict):
                emoji = reaction.get("emoticon", "")
            out.append((peer_id, emoji))
        return out

    async def delete_reaction(self, peer: Peer, msg_id: int) -> None:
        """Remove your own reaction from a message.

        MTProto has no method to remove another user's reaction.
        Sends messages.sendReaction with an empty reaction list, which
        clears the calling user's reaction on the given message.
        """
        input_peer = await self._resolve_peer(peer)
        await self._rpc({
            "_": "messages.sendReaction",
            "peer": input_peer,
            "msg_id": msg_id,
            "reaction": [],
        })

    async def iter_reaction_users(self, peer: Peer, msg_id: int, *, reaction: str | None = None):
        """Iterate over the reactions of a message as an async generator.

        Each item is a raw reaction dict as returned by Telegram. Pass `reaction` with an
        emoji to see only that reaction. Only the first 100 reactions are fetched.
        """
        input_peer = await self._resolve_peer(peer)
        req: dict = {"_": "messages.getMessageReactionsList", "peer": input_peer, "id": msg_id, "limit": 100}
        if reaction:
            req["reaction"] = {"_": "reactionEmoji", "emoticon": reaction}
        result = await self._rpc(req)
        reactions = result.get("reactions", []) if isinstance(result, dict) else []
        for r in reactions:
            yield r

    async def get_custom_emoji_documents(self, document_ids: list[int]) -> list[int]:
        """Look up custom emoji by document ID.

        Returns the IDs of the documents that Telegram found for `document_ids`.
        """
        result = await self._rpc({"_": "messages.getCustomEmojiDocuments", "document_id": document_ids})
        docs = result if isinstance(result, list) else []
        return [d.get("id", 0) for d in docs if isinstance(d, dict)]

    async def save_draft(self, peer: Peer, text: str) -> None:
        """Save `text` as the draft of a chat."""
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.saveDraft", "peer": input_peer, "message": text})

    async def clear_all_drafts(self) -> None:
        """Delete the drafts of all chats."""
        await self._rpc({"_": "messages.clearAllDrafts"})

    async def sync_drafts(self) -> None:
        """Ask Telegram to send all of your drafts again.

        Nothing is returned. The drafts arrive as updates.
        """
        await self._rpc({"_": "messages.getAllDrafts"})
