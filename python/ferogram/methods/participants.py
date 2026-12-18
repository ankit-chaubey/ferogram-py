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


"""Members, admins, bans, rights and join requests."""

from __future__ import annotations

from typing import Any

from .._internal import _srp_answer
from ..types import ChatMember, Peer


class ParticipantMethods:
    """Members, admins, bans, rights and join requests."""

    def _members(self, result: Any) -> list[ChatMember]:
        if not isinstance(result, dict):
            return []
        self._populate_cache(result)
        users = {u.get("id"): u for u in result.get("users") or [] if isinstance(u, dict)}
        return [ChatMember.from_tl(p, users) for p in result.get("participants") or [] if isinstance(p, dict)]

    async def get_chat_administrators(self, peer: Peer) -> list[ChatMember]:
        """Return the administrators of a channel or supergroup as a list of `ChatMember`.

        At most 200 are returned.
        """
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "channels.getParticipants",
            "channel": input_peer,
            "filter": {"_": "channelParticipantsAdmins"},
            "offset": 0,
            "limit": 200,
            "hash": 0,
        })
        return self._members(result)

    async def get_participants(self, peer: Peer, limit: int = 200) -> list[ChatMember]:
        """Return the most recent members of a channel or supergroup, up to `limit`.

        This is `get_participants_filtered()` with the `"recent"` filter.
        """
        return await self.get_participants_filtered(peer, "recent", limit)

    async def get_participants_filtered(self, peer: Peer, filter: str = "recent", limit: int = 200) -> list[ChatMember]:
        """Return members of a channel or supergroup that match a filter, up to `limit`.

        `filter` is one of `"recent"`, `"admins"`, `"kicked"`, `"bots"` and `"contacts"`,
        and any other value raises `ValueError`. Members are fetched in pages of 200.
        """
        input_peer = await self._resolve_peer(peer)
        filter_map = {
            "recent": "channelParticipantsRecent",
            "admins": "channelParticipantsAdmins",
            "kicked": "channelParticipantsKicked",
            "bots": "channelParticipantsBots",
            "contacts": "channelParticipantsContacts",
        }
        if filter not in filter_map:
            raise ValueError(f"unknown participant filter {filter!r}, use one of {sorted(filter_map)}")
        tl_filter = {"_": filter_map[filter]}
        if filter in ("kicked", "contacts"):
            tl_filter["q"] = ""
        out: list[ChatMember] = []
        while len(out) < limit:
            batch = min(200, limit - len(out))
            result = await self._rpc({
                "_": "channels.getParticipants",
                "channel": input_peer,
                "filter": tl_filter,
                "offset": len(out),
                "limit": batch,
                "hash": 0,
            })
            page = self._members(result)
            out.extend(page)
            if len(page) < batch:
                break
        return out

    async def kick_participant(self, peer: Peer, user: str) -> None:
        """Remove a user from a channel or supergroup so that they can join again.

        This bans the user and lifts the ban right away. Use `ban_participant()` to keep
        them out.
        """
        channel = await self._resolve_peer(peer)
        user_peer = await self._resolve_peer(user)
        # Kick = temporary ban then immediate unban so the user can rejoin.
        await self._rpc({
            "_": "channels.editBanned",
            "channel": channel,
            "participant": user_peer,
            "banned_rights": {
                "_": "chatBannedRights",
                "until_date": 0,
                "view_messages": True,
            },
        })
        await self._rpc({
            "_": "channels.editBanned",
            "channel": channel,
            "participant": user_peer,
            "banned_rights": {"_": "chatBannedRights", "until_date": 0},
        })

    async def ban_participant(self, peer: Peer, user: str) -> None:
        """Ban a user from a channel or supergroup with no end date."""
        channel = await self._resolve_peer(peer)
        user_peer = await self._resolve_peer(user)
        await self._rpc({
            "_": "channels.editBanned",
            "channel": channel,
            "participant": user_peer,
            "banned_rights": {
                "_": "chatBannedRights",
                "until_date": 0,
                "view_messages": True,
            },
        })

    async def ban_participant_until(self, peer: Peer, user: str, until_date: int) -> None:
        """Ban a user from a channel or supergroup until a time.

        `until_date` is a Unix timestamp.
        """
        channel = await self._resolve_peer(peer)
        user_peer = await self._resolve_peer(user)
        await self._rpc({
            "_": "channels.editBanned",
            "channel": channel,
            "participant": user_peer,
            "banned_rights": {
                "_": "chatBannedRights",
                "until_date": until_date,
                "view_messages": True,
            },
        })

    _DEFAULT_ADMIN_RIGHTS = (
        "change_info", "post_messages", "edit_messages", "delete_messages",
        "ban_users", "invite_users", "pin_messages", "manage_call", "manage_topics",
    )

    async def promote_participant(self, peer: Peer, user: str, rights: list[str] | None = None, *, title: str = "") -> None:
        """Promote a user to admin.

        `rights` is now exact, not additive: pass e.g. `["delete_messages"]`
        for a limited admin with only that permission. Omit it for the
        previous default (full admin) behavior. Valid right names: change_info,
        post_messages, edit_messages, delete_messages, ban_users, invite_users,
        pin_messages, add_admins, anonymous, manage_call, other, manage_topics,
        post_stories, edit_stories, delete_stories, manage_direct_messages,
        manage_ranks, manage_linked_peers.
        """
        channel = await self._resolve_peer(peer)
        user_peer = await self._resolve_peer(user)
        chosen = rights if rights is not None else self._DEFAULT_ADMIN_RIGHTS
        admin_rights: dict = {"_": "chatAdminRights", **{r: True for r in chosen}}
        await self._rpc({
            "_": "channels.editAdmin",
            "channel": channel,
            "user_id": user_peer,
            "admin_rights": admin_rights,
            "rank": title,
        })

    async def demote_participant(self, peer: Peer, user: str) -> None:
        """Remove all admin rights from a user in a channel or supergroup."""
        channel = await self._resolve_peer(peer)
        user_peer = await self._resolve_peer(user)
        await self._rpc({
            "_": "channels.editAdmin",
            "channel": channel,
            "user_id": user_peer,
            "admin_rights": {"_": "chatAdminRights"},
            "rank": "",
        })

    async def invite_users(self, peer: Peer, user_ids: list[int]) -> None:
        """Add users to a chat.

        For channels and supergroups one request is sent per user. For basic groups the
        new members don't get the earlier messages.
        """
        input_peer = await self._resolve_peer(peer)
        t = input_peer.get("_", "")
        if "Channel" in t:
            for uid in user_ids:
                user_peer = {"_": "inputUser", "user_id": uid, "access_hash": self._peer_cache.get_user(uid) or 0}
                await self._rpc({"_": "channels.inviteToChannel", "channel": input_peer, "users": [user_peer]})
        else:
            for uid in user_ids:
                await self._rpc({"_": "messages.addChatUser", "chat_id": input_peer.get("chat_id", 0), "user_id": uid, "fwd_limit": 0})

    async def edit_chat_default_banned_rights(self, peer: Peer, restrictions: dict[str, bool]) -> None:
        """Set what all members may do by default in a chat.

        `restrictions` maps a right to True if it is allowed and to False if it is
        taken away, for example `{"send_messages": False, "send_polls": False}`. The names
        are the flags of Telegram's `chatBannedRights`, such as `send_messages`,
        `send_media`, `send_stickers`, `send_polls`, `invite_users` and `pin_messages`.
        """
        input_peer = await self._resolve_peer(peer)
        banned_rights = {"_": "chatBannedRights", "until_date": 0}
        banned_rights.update({k: not v for k, v in restrictions.items()})
        await self._rpc({"_": "messages.editChatDefaultBannedRights", "peer": input_peer, "banned_rights": banned_rights})

    async def transfer_chat_ownership(self, peer: Peer, new_owner_id: int,
                                      password: str | None = None) -> None:
        """Hand the chat over to another user. Telegram requires the account's 2FA password."""
        input_peer = await self._resolve_peer(peer)
        new_owner = {"_": "inputUser", "user_id": new_owner_id, "access_hash": self._peer_cache.get_user(new_owner_id) or 0}
        if password is None:
            srp: dict = {"_": "inputCheckPasswordEmpty"}
        else:
            srp = _srp_answer(await self._rpc({"_": "account.getPassword"}), password)
        await self._rpc({
            "_": "messages.editChatCreator",
            "peer": input_peer,
            "user_id": new_owner,
            "password": srp,
        })

    async def get_admins_with_invites(self, peer: Peer) -> list[tuple[int, int]]:
        """Return the admins who created invite links, as `(admin_id, invites_count)`
        tuples.
        """
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({"_": "messages.getAdminsWithInvites", "peer": input_peer})
        admins = result.get("admins", []) if isinstance(result, dict) else []
        return [(a.get("admin_id", 0), a.get("invites_count", 0)) for a in admins]

    async def join_request(self, peer: Peer, user_id: int, approve: bool) -> None:
        """Approve or decline the join request of one user.

        `approve=True` lets the user in and `approve=False` declines the request.
        """
        input_peer = await self._resolve_peer(peer)
        ah = self._peer_cache.get_user(user_id) or 0
        user = {"_": "inputUser", "user_id": user_id, "access_hash": ah}
        if approve:
            await self._rpc({"_": "messages.hideChatJoinRequest", "peer": input_peer, "user_id": user, "approved": True})
        else:
            await self._rpc({"_": "messages.hideChatJoinRequest", "peer": input_peer, "user_id": user, "approved": False})

    async def all_join_requests(self, peer: Peer, approve: bool, link: str | None = None) -> None:
        """Approve or decline all pending join requests of a chat.

        Pass `link` to handle only the requests that came through that invite link.
        """
        input_peer = await self._resolve_peer(peer)
        req: dict = {"_": "messages.hideAllChatJoinRequests", "peer": input_peer, "approved": approve}
        if link:
            req["link"] = link
        await self._rpc(req)
