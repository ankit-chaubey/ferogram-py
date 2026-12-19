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

import re
import time
from typing import Any
from urllib.parse import parse_qs, urlparse

from ..types import Chat, User
from .peer_cache import PeerCache


_LINK = re.compile(r"^(?:https?://)?(?:www\.)?(?:t|telegram)\.me/(.+)$", re.IGNORECASE)
_PHONE = re.compile(r"^\+?[\d\s().-]{5,}$")
_USERNAME_TTL = 600.0
_CHANNEL_ID_BASE = 1_000_000_000_000


async def resolve_peer(client: Any, peer: Any) -> dict:
    """Convert any peer representation to a TL InputPeer dict.

    Besides IDs and objects, a string can be `"me"`, a username (`"@name"`), a
    `t.me` link to a chat or message, a `tg://resolve` link or a phone number.
    """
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
        "Pass a username '@name', a t.me link, a phone number, 'me', an integer ID, or a typed TL object."
    )


async def _resolve_str_peer(client: Any, peer: str) -> dict:
    text = peer.strip()
    if text.lower().startswith("tg://"):
        return await _resolve_tg_link(client, text)
    link = _LINK.match(text)
    if link:
        return await _resolve_t_me_path(client, link.group(1))
    if _PHONE.match(text):
        phone = re.sub(r"\D", "", text)
        result = await client._rpc({"_": "contacts.resolvePhone", "phone": phone})
        return _input_peer_from_resolved(client, result, f"phone number {peer!r}")
    uname = text.lstrip("@")
    if "/" in uname:
        uname = uname.rstrip("/").split("/")[-1]
    return await _resolve_username(client, uname)


async def _resolve_tg_link(client: Any, link: str) -> dict:
    url = urlparse(link)
    query = parse_qs(url.query)
    if url.netloc == "resolve" and query.get("domain"):
        return await _resolve_username(client, query["domain"][0])
    if url.netloc == "user" and query.get("id", [""])[0].isdigit():
        return await _resolve_int_peer(client, int(query["id"][0]))
    raise ValueError(f"Cannot resolve peer {link!r}. Only tg://resolve and tg://user links are supported.")


async def _resolve_t_me_path(client: Any, path: str) -> dict:
    parts = path.split("?")[0].split("#")[0].strip("/").split("/")
    first = parts[0]
    if first.startswith("+") or first.lower() == "joinchat":
        raise ValueError("An invite link does not name a chat you can address yet. Use join_invite_link() first.")
    if first == "c" and len(parts) > 1 and parts[1].isdigit():
        return await _resolve_int_peer(client, -(_CHANNEL_ID_BASE + int(parts[1])))
    if first == "s" and len(parts) > 1:
        first = parts[1]
    return await _resolve_username(client, first.lstrip("@"))


async def _resolve_username(client: Any, uname: str) -> dict:
    """Resolve a username, remembering the answer for a few minutes."""
    key = uname.lower()
    cache = getattr(client, "_username_cache", None)
    if cache is None:
        cache = client._username_cache = {}
    hit = cache.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    result = await client._rpc({"_": "contacts.resolveUsername", "username": uname})
    found = _input_peer_from_resolved(client, result, f"username {uname!r}")
    cache[key] = (time.monotonic() + _USERNAME_TTL, found)
    return found


def _input_peer_from_resolved(client: Any, result: Any, what: str) -> dict:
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
    raise ValueError(f"Could not resolve {what}")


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
