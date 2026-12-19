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

from typing import Any, AsyncIterator

from .._internal import _as_input_channel, _srp_answer
from ..errors import UserNotParticipant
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

    async def get_participants(self, peer: Peer, limit: int | None = 200, *, search: str = "",
                               filter: str = "recent") -> list[ChatMember]:
        """Return the members of a group or channel as a list, up to `limit`.

        This is `iter_participants()` collected into a list, and takes the same
        `search` and `filter` arguments. `limit=None` returns every member Telegram
        lets you list.
        """
        return [m async for m in self.iter_participants(peer, limit, search=search, filter=filter)]

    async def iter_participants(self, peer: Peer, limit: int | None = None, *, search: str = "",
                                filter: str = "recent") -> AsyncIterator[ChatMember]:
        """Iterate over the members of a group, supergroup or channel::

            async for member in app.iter_participants(chat, search="ann"):
                print(member.user_id, member.user)

        `search` keeps members whose name or username contains the text and works
        with the filters `"recent"`, `"kicked"`, `"banned"` and `"contacts"`.
        `filter` is one of `"recent"`, `"admins"`, `"kicked"`, `"banned"`,
        `"bots"` and `"contacts"`, and any other value raises `ValueError`.
        `"kicked"` lists users that are removed, `"banned"` those with restricted
        rights too. Members of supergroups and channels come in pages of 200. A
        basic group is read in one request and supports `search` and the filters
        `"recent"`, `"admins"` and `"bots"`.
        """
        tl_filter = self._participant_filter(filter, search)
        input_peer = await self._resolve_peer(peer)
        kind = input_peer.get("_")
        if kind == "inputPeerChat":
            for member in await self._basic_group_members(input_peer["chat_id"], filter, search, limit):
                yield member
            return
        if kind != "inputPeerChannel":
            raise ValueError("members can only be listed for groups and channels")
        channel = _as_input_channel(input_peer, "iter_participants")
        count = 0
        while limit is None or count < limit:
            batch = 200 if limit is None else min(200, limit - count)
            result = await self._rpc({
                "_": "channels.getParticipants",
                "channel": channel,
                "filter": tl_filter,
                "offset": count,
                "limit": batch,
                "hash": 0,
            })
            page = self._members(result)
            for member in page:
                yield member
            count += len(page)
            if len(page) < batch:
                return

    @staticmethod
    def _participant_filter(filter: str, search: str) -> dict:
        names = {
            "recent": "channelParticipantsRecent",
            "admins": "channelParticipantsAdmins",
            "kicked": "channelParticipantsKicked",
            "banned": "channelParticipantsBanned",
            "bots": "channelParticipantsBots",
            "contacts": "channelParticipantsContacts",
        }
        if filter not in names:
            raise ValueError(f"unknown participant filter {filter!r}, use one of {sorted(names)}")
        if filter == "recent" and search:
            return {"_": "channelParticipantsSearch", "q": search}
        if filter in ("kicked", "banned", "contacts"):
            return {"_": names[filter], "q": search}
        if search:
            raise ValueError(f"search does not work with the {filter!r} filter")
        return {"_": names[filter]}

    async def _basic_group_members(self, chat_id: int, filter: str, search: str,
                                   limit: int | None) -> list[ChatMember]:
        if filter not in ("recent", "admins", "bots"):
            raise ValueError(f"basic groups only support the filters 'recent', 'admins' and 'bots', not {filter!r}")
        result = await self._rpc({"_": "messages.getFullChat", "chat_id": chat_id})
        if not isinstance(result, dict):
            return []
        self._populate_cache(result)
        participants = ((result.get("full_chat") or {}).get("participants") or {}).get("participants") or []
        users = {u.get("id"): u for u in result.get("users") or [] if isinstance(u, dict)}
        members = [ChatMember.from_tl(p, users) for p in participants if isinstance(p, dict)]
        if filter == "admins":
            members = [m for m in members if m.is_admin]
        elif filter == "bots":
            members = [m for m in members if m.user is not None and m.user.is_bot]
        if search:
            needle = search.casefold()
            members = [
                m for m in members if m.user is not None
                and needle in f"{m.user.first_name} {m.user.last_name} {m.user.username or ''}".casefold()
            ]
        return members if limit is None else members[:limit]

    async def get_chat_member(self, peer: Peer, user: Peer) -> ChatMember | None:
        """Return one member of a group or channel as a `ChatMember`, or None if
        the user is not in it.
        """
        input_peer = await self._resolve_peer(peer)
        user_peer = await self._resolve_peer(user)
        if input_peer.get("_") == "inputPeerChannel":
            try:
                result = await self._rpc({
                    "_": "channels.getParticipant",
                    "channel": _as_input_channel(input_peer, "get_chat_member"),
                    "participant": user_peer,
                })
            except UserNotParticipant:
                return None
            if not isinstance(result, dict) or not isinstance(result.get("participant"), dict):
                return None
            self._populate_cache(result)
            users = {u.get("id"): u for u in result.get("users") or [] if isinstance(u, dict)}
            return ChatMember.from_tl(result["participant"], users)
        if input_peer.get("_") == "inputPeerChat":
            wanted = user_peer.get("user_id")
            for member in await self._basic_group_members(input_peer["chat_id"], "recent", "", None):
                if member.user_id == wanted:
                    return member
            return None
        raise ValueError("get_chat_member: peer must be a group or channel")

    async def get_participants_filtered(self, peer: Peer, filter: str = "recent", limit: int = 200) -> list[ChatMember]:
        """Return members that match a filter, up to `limit`.

        Same as `get_participants()` with `filter` as the second argument. `filter` is
        one of `"recent"`, `"admins"`, `"kicked"`, `"banned"`, `"bots"` and `"contacts"`.
        """
        return await self.get_participants(peer, limit, filter=filter)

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
