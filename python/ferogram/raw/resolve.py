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

"""Turning ids, usernames and objects into input peers."""

from __future__ import annotations

from typing import Any

from ..types import Chat, User
from .peer_cache import PeerCache


async def resolve_peer(client: Any, peer: Any) -> dict:
    """Convert any peer representation to a TL InputPeer dict."""
    if isinstance(peer, dict):
        return peer
    if hasattr(peer, "to_dict"):
        return peer.to_dict()
    if isinstance(peer, (User, Chat)):
        peer = peer.id
    if isinstance(peer, str) and peer.lower() in ("me", "self"):
        return {"_": "inputPeerSelf"}
    if isinstance(peer, str):
        return await _resolve_str_peer(client, peer)
    if isinstance(peer, int):
        return await _resolve_int_peer(client, peer)
    raise ValueError(
        f"Cannot resolve peer {peer!r}. "
        "Pass a username '@name', 'me', an integer ID, or a typed TL object."
    )


async def _resolve_str_peer(client: Any, peer: str) -> dict:
    uname = peer.lstrip("@")
    if "/" in uname:
        uname = uname.rstrip("/").split("/")[-1]
    result = await client._rpc({"_": "contacts.resolveUsername", "username": uname})
    found_peer = result.get("peer", {}) if isinstance(result, dict) else {}
    t = found_peer.get("_", "")
    if t == "peerUser":
        uid = found_peer.get("user_id", 0)
        for u in result.get("users") or []:
            if u.get("id") == uid:
                ah = u.get("access_hash", 0)
                client._peer_cache.store_user(uid, ah)
                return {"_": "inputPeerUser", "user_id": uid, "access_hash": ah}
        return {"_": "inputPeerUser", "user_id": uid, "access_hash": 0}
    if t == "peerChannel":
        # A community is addressed on the wire exactly like a channel (there
        # is no `peerCommunity`), so this branch also covers usernames that
        # resolve to a community. The actual `Chat` entry in `result.chats`
        # tells us whether it's a channel or a community, so it's cached in
        # the right bucket.
        cid = found_peer.get("channel_id", 0)
        for ch in result.get("chats") or []:
            if ch.get("id") == cid:
                ah = ch.get("access_hash", 0)
                client._peer_cache.store_chat_entity(ch)
                return {"_": "inputPeerChannel", "channel_id": cid, "access_hash": ah}
        return {"_": "inputPeerChannel", "channel_id": cid, "access_hash": 0}
    if t == "peerChat":
        return {"_": "inputPeerChat", "chat_id": found_peer.get("chat_id", 0)}
    raise ValueError(f"Could not resolve username {peer!r}")


async def _resolve_int_peer(client: Any, peer_id: int) -> dict:
    cache: PeerCache = client._peer_cache

    if peer_id > 0:
        # --- user ---
        ah = cache.get_user(peer_id)
        if ah is not None:
            return {"_": "inputPeerUser", "user_id": peer_id, "access_hash": ah}
        # cache miss: fetch from API
        # users.getUsers returns a list directly, not a dict
        result = await client.invoke(_make_get_users([peer_id]))
        users = result if isinstance(result, list) else result.get("users") or []
        for u in users:
            if u.get("id") == peer_id:
                ah = u.get("access_hash", 0)
                cache.store_user(peer_id, ah)
                return {"_": "inputPeerUser", "user_id": peer_id, "access_hash": ah}
        raise ValueError(f"User {peer_id} not found")

    else:
        abs_id = abs(peer_id)
        if abs_id <= 1_000_000_000:
            # regular group chat, no access_hash needed
            return {"_": "inputPeerChat", "chat_id": abs_id}

        # supergroup / channel / community - all three share the same id
        # space and are addressed via inputPeerChannel on the wire, so a
        # cache hit in either bucket is enough to answer without a fetch.
        channel_id = abs_id - 1_000_000_000_000 if abs_id >= 1_000_000_000_000 else abs_id - 1_000_000_000
        ah = cache.get_channel(channel_id)
        if ah is not None:
            return {"_": "inputPeerChannel", "channel_id": channel_id, "access_hash": ah}
        ah = cache.get_community(channel_id)
        if ah is not None:
            return {"_": "inputPeerChannel", "channel_id": channel_id, "access_hash": ah}
        # cache miss: fetch from API
        result = await client.invoke(_make_get_channels([channel_id]))
        chats = result.get("chats") or [] if isinstance(result, dict) else result or []
        for ch in chats:
            if ch.get("id") == channel_id:
                ah = ch.get("access_hash", 0)
                cache.store_chat_entity(ch)
                return {"_": "inputPeerChannel", "channel_id": channel_id, "access_hash": ah}
        raise ValueError(f"Channel/supergroup/community {peer_id} not found")


def _make_get_users(user_ids: list[int]) -> dict:
    return {
        "_": "users.getUsers",
        "id": [{"_": "inputUser", "user_id": uid, "access_hash": 0} for uid in user_ids],
    }


def _make_get_channels(channel_ids: list[int]) -> dict:
    return {
        "_": "channels.getChannels",
        "id": [{"_": "inputChannel", "channel_id": cid, "access_hash": 0} for cid in channel_ids],
    }
