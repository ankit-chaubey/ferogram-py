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


"""Dialog list, pinning, archiving and history deletion."""

from __future__ import annotations

from ..types import Dialog, Peer


class DialogMethods:
    """Dialog list, pinning, archiving and history deletion."""

    async def get_dialogs(self, limit: int = 100) -> list[Dialog]:
        """Fetch up to `limit` dialogs, which are chats together with their latest
        message and unread counts, in Telegram's order.
        """
        result = await self._rpc({
            "_": "messages.getDialogs",
            "offset_date": 0,
            "offset_id": 0,
            "offset_peer": {"_": "inputPeerEmpty"},
            "limit": limit,
            "hash": 0,
            "exclude_pinned": False,
        })
        if not isinstance(result, dict):
            return []
        self._populate_cache(result)
        dialogs = result.get("dialogs", []) or []
        chat_map = {c.get("id"): c for c in (result.get("chats") or []) if isinstance(c, dict) and c.get("id") is not None}
        for d in dialogs:
            if not isinstance(d, dict):
                continue
            # dialogCommunity has no `peer` field - it's addressed by
            # `community_id` instead, since there is no Peer::Community on
            # the wire. Attach the resolved chat under "chat" either way so
            # callers don't need to branch on the dialog's `_` type.
            if d.get("_") == "dialogCommunity":
                d["chat"] = chat_map.get(d.get("community_id"))
            else:
                peer = d.get("peer") or {}
                cid = peer.get("user_id") or peer.get("chat_id") or peer.get("channel_id")
                d["chat"] = chat_map.get(cid)
        return [Dialog.from_tl(d) for d in dialogs if isinstance(d, dict)]

    async def get_pinned_dialogs(self, folder_id: int = 0) -> list[int]:
        """Return the IDs of the pinned chats in a folder.

        `folder_id` is 0 for the main chat list (default) and 1 for the archive. Pinned
        communities are returned as the negative number `-(1_000_000_000 + community_id)`.
        """
        result = await self._rpc({"_": "messages.getPinnedDialogs", "folder_id": folder_id})
        dialogs = result.get("dialogs", []) if isinstance(result, dict) else []
        out = []
        for d in dialogs:
            if not isinstance(d, dict):
                continue
            if d.get("_") == "dialogCommunity":
                cid = d.get("community_id")
                if cid:
                    out.append(-(1_000_000_000 + cid))
                continue
            peer = d.get("peer", {})
            if isinstance(peer, dict):
                out.append(peer.get("user_id") or peer.get("chat_id") or peer.get("channel_id") or 0)
        return out

    async def archive_chat(self, peer: Peer) -> None:
        """Move a chat to the archive."""
        input_peer = await self._resolve_peer(peer)
        await self._rpc({
            "_": "folders.editPeerFolders",
            "folder_peers": [{"_": "inputFolderPeer", "peer": input_peer, "folder_id": 1}],
        })

    async def unarchive_chat(self, peer: Peer) -> None:
        """Move a chat out of the archive into the main chat list."""
        input_peer = await self._resolve_peer(peer)
        await self._rpc({
            "_": "folders.editPeerFolders",
            "folder_peers": [{"_": "inputFolderPeer", "peer": input_peer, "folder_id": 0}],
        })

    async def pin_dialog(self, peer: Peer) -> None:
        """Pin a chat to the top of your chat list."""
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.toggleDialogPin", "peer": {"_": "inputDialogPeer", "peer": input_peer}, "pinned": True})

    async def unpin_dialog(self, peer: Peer) -> None:
        """Unpin a chat from your chat list."""
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.toggleDialogPin", "peer": {"_": "inputDialogPeer", "peer": input_peer}, "pinned": False})

    async def delete_dialog(self, peer: Peer) -> None:
        """Delete the history of a chat, for you only.

        Other members keep their messages. See `delete_chat_history()` for more control.
        """
        await self.delete_chat_history(peer, max_id=0, revoke=False)

    async def delete_chat_history(self, peer: Peer, max_id: int = 0, revoke: bool = False) -> None:
        """Delete messages of a chat in bulk.

        Messages up to and including `max_id` are deleted, and 0 deletes everything.
        `revoke=True` deletes them for the other side as well, where Telegram allows it.
        """
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.deleteHistory", "peer": input_peer, "max_id": max_id, "revoke": revoke})

    async def iter_dialogs(self, *, limit: int | None = None):
        """Iterate over your dialogs as an async generator::

            async for dialog in app.iter_dialogs(limit=50):
                print(dialog.chat.title, dialog.unread_count)

        Without `limit` it fetches up to 5000 dialogs.
        """
        fetch_limit = limit if limit is not None else 5000
        dialogs = await self.get_dialogs(fetch_limit)
        for d in dialogs:
            yield d
