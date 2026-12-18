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


"""Invite links."""

from __future__ import annotations

from .._internal import (
    _extract_invite_hash,
)
from ..types import Chat, Peer


class InviteMethods:
    """Invite links."""

    async def invite_links(self, peer: Peer, *, primary_only: bool = False, revoked: bool = False, limit: int = 100):
        """List the invite links you created in a chat, or export one.

        Returns the raw response dict from Telegram. With `primary_only=True` it calls
        `messages.exportChatInvite` instead and returns that response. Otherwise it lists
        up to `limit` links, and `revoked=True` lists the revoked ones.
        """
        input_peer = await self._resolve_peer(peer)
        if primary_only:
            return await self._rpc({"_": "messages.exportChatInvite", "peer": input_peer})
        me = await self.get_me()
        return await self._rpc({
            "_": "messages.getExportedChatInvites",
            "peer": input_peer,
            "admin_id": {"_": "inputUser", "user_id": me.id, "access_hash": self._peer_cache.get_user(me.id) or 0},
            "revoked": revoked,
            "limit": limit,
        })

    async def iter_invite_links(self, peer: Peer, *, revoked: bool = False):
        """Iterate over the invite links you created in a chat as an async generator.

        Each item is a raw invite dict. `revoked=True` lists the revoked links. Only the
        first 100 links are fetched.
        """
        result = await self.invite_links(peer, revoked=revoked, limit=100)
        invites = result.get("invites", []) if isinstance(result, dict) else []
        for link in invites:
            yield link

    async def iter_invite_link_members(self, peer: Peer, link: str, *, requested: bool = False):
        """Iterate over the users who joined through an invite link as an async generator.

        Each item is a raw importer dict. `requested=True` lists the pending join requests
        instead of the users who already joined. Only the first 100 are fetched.
        """
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "messages.getChatInviteImporters",
            "peer": input_peer,
            "link": link,
            "requested": requested,
            "offset_date": 0,
            "offset_user": {"_": "inputUserEmpty"},
            "limit": 100,
        })
        importers = result.get("importers", []) if isinstance(result, dict) else []
        for m in importers:
            yield m

    async def edit_invite_link(self, peer: Peer, link: str, *, expire_date: int | None = None,
                                usage_limit: int | None = None, request_needed: bool | None = None,
                                title: str | None = None):
        """Change an invite link and return Telegram's raw response.

        `expire_date` is a Unix timestamp, `usage_limit` is the number of users who may
        join with the link, `request_needed` makes joining require admin approval, and
        `title` is a label for the link. Arguments left as None are not changed.
        """
        input_peer = await self._resolve_peer(peer)
        req: dict = {"_": "messages.editExportedChatInvite", "peer": input_peer, "link": link}
        if expire_date is not None:
            req["expire_date"] = expire_date
        if usage_limit is not None:
            req["usage_limit"] = usage_limit
        if request_needed is not None:
            req["request_needed"] = request_needed
        if title is not None:
            req["title"] = title
        return await self._rpc(req)

    async def revoke_invite_link(self, peer: Peer, link: str):
        """Revoke an invite link and return Telegram's raw response."""
        input_peer = await self._resolve_peer(peer)
        return await self._rpc({"_": "messages.editExportedChatInvite", "peer": input_peer, "link": link, "revoked": True})

    async def delete_invite_link(self, peer: Peer, link: str) -> None:
        """Delete an invite link.

        Telegram expects the link to be revoked first, see `revoke_invite_link()`.
        """
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.deleteExportedChatInvite", "peer": input_peer, "link": link})

    async def clear_revoked_invite_links(self, peer: Peer) -> None:
        """Delete all revoked invite links that you created in a chat."""
        input_peer = await self._resolve_peer(peer)
        me = await self.get_me()
        ah = self._peer_cache.get_user(me.id) or 0
        await self._rpc({
            "_": "messages.deleteRevokedExportedChatInvites",
            "peer": input_peer,
            "admin_id": {"_": "inputUser", "user_id": me.id, "access_hash": ah},
        })

    async def resolve_invite_link(self, link: str):
        """Look up an invite link without joining and return Telegram's raw response.

        The response describes the chat behind the link. `link` can be the full link or
        just its hash.
        """
        return await self._rpc({"_": "messages.checkChatInvite", "hash": _extract_invite_hash(link)})

    async def join_invite_link(self, link: str) -> Chat | None:
        """Join a chat from an invite link and return it.

        Returns None when Telegram answers with `chatInviteJoinResultWebView`:
        the join isn't complete until that bot flow is driven.
        """
        result = await self._rpc({"_": "messages.importChatInvite", "hash": _extract_invite_hash(link)})
        return self._chat_from_updates(result)
