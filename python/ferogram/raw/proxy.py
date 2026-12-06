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

"""
Raw TL API proxy. Usage:

    await client.raw.messages.GetHistory(peer="@durov", limit=10)

Peer fields auto-resolve, required int fields default to 0, random_id is auto-generated.
"""
from __future__ import annotations

import random
import re
from typing import Any

from ..types import Chat, User

_INT_TYPES   = {"int", "long", "int32", "int64", "int128", "int256", "Int", "Long"}
_FLOAT_TYPES = {"double"}
_STR_TYPES   = {"string"}
_BYTES_TYPES = {"bytes"}
_BOOL_TYPES  = {"Bool"}
_VECTOR_RE   = re.compile(r"[Vv]ector<(.+)>")

_MISSING = object()


def _auto_default(ftype: str) -> Any:
    """Return zero-value for required primitive field, or _MISSING for TL objects."""
    if ftype in _INT_TYPES:     return 0
    if ftype in _FLOAT_TYPES:   return 0.0
    if ftype in _STR_TYPES:     return ""
    if ftype in _BYTES_TYPES:   return b""
    if ftype in _BOOL_TYPES:    return False
    if _VECTOR_RE.match(ftype): return []
    return _MISSING  # TL object - user must provide


_PEER_FTYPES = {"InputPeer", "InputUser", "InputChannel"}


def _tl_name(namespace: str, class_name: str) -> str:
    """("messages", "GetHistory") → "messages.getHistory"
       ("_base",    "InputPeer")  → "inputPeer"
    """
    snake = class_name[0].lower() + class_name[1:]
    if namespace == "_base":
        return snake
    return f"{namespace}.{snake}"



class RawProxy:
    """Exposes every TL namespace as an attribute."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def __getattr__(self, namespace: str) -> "NamespaceProxy":
        if namespace.startswith("_"):
            raise AttributeError(namespace)
        return NamespaceProxy(self._client, namespace)


class NamespaceProxy:
    """Exposes every function in the given namespace."""

    def __init__(self, client: Any, namespace: str) -> None:
        self._client    = client
        self._namespace = namespace

    def __getattr__(self, method_name: str) -> "MethodCaller":
        if method_name.startswith("_"):
            raise AttributeError(method_name)
        return MethodCaller(self._client, self._namespace, method_name)

    def __repr__(self) -> str:
        return f"NamespaceProxy({self._namespace!r})"


class MethodCaller:
    """Resolves peers, auto-fills primitive defaults, and invokes the TL function."""

    def __init__(self, client: Any, namespace: str, method: str) -> None:
        self._client    = client
        self._namespace = namespace
        self._method    = method

    async def __call__(self, **kwargs: Any) -> Any:
        from .generated._tl_schema import _SCHEMA
        from .generated import functions as _functions

        tl_key = _tl_name(self._namespace, self._method)

        ns_mod = getattr(_functions, self._namespace, None)
        if ns_mod is None:
            raise AttributeError(
                f"ferogram.raw has no namespace {self._namespace!r}. "
                f"Available: {[x for x in dir(_functions) if not x.startswith('_')]}"
            )

        cls = getattr(ns_mod, self._method, None)
        if cls is None:
            raise AttributeError(
                f"ferogram.raw.{self._namespace} has no method {self._method!r}"
            )

        if tl_key not in _SCHEMA:
            raise KeyError(f"TL schema has no entry for {tl_key!r}")

        _cid, schema_fields = _SCHEMA[tl_key]

        for fname, ftype, flag_bit in schema_fields:
            if fname not in kwargs:
                continue
            if (ftype in _PEER_FTYPES
                    and not isinstance(kwargs[fname], dict)
                    and not hasattr(kwargs[fname], "to_dict")):
                kwargs[fname] = await self._client._resolve_peer(kwargs[fname])

        # Generate random_id BEFORE auto-defaults so _auto_default("long")==0
        # doesn't clobber it, causing Telegram to reject with RANDOM_ID_EMPTY.
        if "random_id" in {f[0] for f in schema_fields} and "random_id" not in kwargs:
            kwargs["random_id"] = random.randint(-(2**63), 2**63 - 1)

        for fname, ftype, flag_bit in schema_fields:
            if flag_bit is not None:
                continue           # optional - skip
            if fname in kwargs:
                continue           # user provided - skip
            default = _auto_default(ftype)
            if default is not _MISSING:
                kwargs[fname] = default

        try:
            fn = cls(**kwargs)
        except TypeError as e:
            raise TypeError(
                f"client.raw.{self._namespace}.{self._method}() - {e}\n"
                f"Required fields: {[f[0] for f in schema_fields if f[2] is None]}"
            ) from e

        return await self._client.invoke(fn)

    def __repr__(self) -> str:
        return f"MethodCaller({self._namespace!r}, {self._method!r})"



_COMMUNITY_TYPES = {"community", "communityForbidden"}
_CHANNEL_TYPES   = {"channel", "channelForbidden"}
_BASIC_CHAT_TYPES = {"chat", "chatForbidden"}


class PeerCache:
    """access_hash cache for users, channels, communities, and basic groups.

    A community is wire-compatible with a channel (addressed via
    `inputPeerChannel`/`inputChannel`, keyed by the same id space), but it is
    tracked in its own bucket so it never collapses into a plain channel
    entry - mirrors `ferogram::peer_cache::PeerCache` in the Rust core.
    """

    def __init__(self) -> None:
        self._users:      dict[int, int] = {}    # user_id      → access_hash
        self._channels:   dict[int, int] = {}    # channel_id   → access_hash
        self._communities: dict[int, int] = {}   # community_id → access_hash
        self._chats:      set[int]       = set() # basic group ids (no hash)
        # Channels seen with min=true: real channels, no usable access_hash
        # yet. Never put these in _chats - that would make them resolve as
        # a basic InputPeerChat, which is a fatal RPC failure. Mirrors
        # ferogram-rust's `channels_min`.
        self.channels_min: set[int] = set()
        # user_id -> (peer_id, msg_id) for min users seen in a message
        # context, addressable only via InputPeerUserFromMessage. Python
        # doesn't populate this itself yet (that needs per-message context
        # threading through _populate_cache, which nothing calls with today),
        # but it round-trips whatever a Rust-core session already saved here
        # instead of silently dropping it on the next save.
        self.min_contexts: dict[int, tuple[int, int]] = {}
        # Set whenever a store_* call actually changes something, so the
        # client knows a disk flush is worth doing instead of writing an
        # unchanged snapshot every autosave tick.
        self.dirty = False

    def store_user(self, user_id: int, access_hash: int) -> None:
        self._store_hash(self._users, user_id, access_hash)

    def store_channel(self, channel_id: int, access_hash: int) -> None:
        self._store_hash(self._channels, channel_id, access_hash)
        self.channels_min.discard(channel_id)

    def store_community(self, community_id: int, access_hash: int) -> None:
        self._store_hash(self._communities, community_id, access_hash)

    def store_channel_min(self, channel_id: int) -> None:
        """Track a channel seen with min=true. No access_hash yet - just
        existence, so `_resolve_int_peer` doesn't have to guess whether an
        uncached id is a channel worth fetching or something else."""
        if channel_id not in self._channels and channel_id not in self.channels_min:
            self.channels_min.add(channel_id)
            self.dirty = True

    def _store_hash(self, bucket: dict[int, int], key: int, access_hash: int) -> None:
        # Never overwrite a valid non-zero hash with zero - a zero hash from
        # a later, less-detailed response shouldn't clobber one we already
        # resolved. Same rule as ferogram-rust's cache_user/cache_chat.
        if access_hash != 0:
            if bucket.get(key) != access_hash:
                bucket[key] = access_hash
                self.dirty = True
        elif key not in bucket:
            bucket[key] = 0
            self.dirty = True

    def store_chat(self, chat_id: int) -> None:
        if chat_id not in self._chats:
            self._chats.add(chat_id)
            self.dirty = True

    def store_chat_entity(self, chat: dict) -> None:
        """Route a raw `Chat` dict into the right bucket by its `_` type.

        Covers `channel`/`channelForbidden`, `community`/`communityForbidden`
        (both keyed by id + access_hash, addressed like a channel on the
        wire), and basic `chat`/`chatForbidden` (existence only, no hash).
        A min channel is tracked in `channels_min` (existence only, mirrors
        ferogram-rust); a min community or anything else with `min` is
        skipped, same as before.
        """
        if not isinstance(chat, dict):
            return
        t = chat.get("_", "")
        cid = chat.get("id")
        if cid is None:
            return
        if chat.get("min"):
            if t in _CHANNEL_TYPES:
                self.store_channel_min(cid)
            return
        if t in _COMMUNITY_TYPES:
            ah = chat.get("access_hash")
            if ah is not None:
                self.store_community(cid, ah)
        elif t in _CHANNEL_TYPES:
            ah = chat.get("access_hash")
            if ah is not None:
                self.store_channel(cid, ah)
        elif t in _BASIC_CHAT_TYPES:
            self.store_chat(cid)
        # anything else (e.g. chatEmpty) is a no-op - mirrors the catch-all
        # arm in ferogram-rust's PeerCache::cache_chat

    def to_persisted(self) -> tuple[list[tuple], list[tuple]]:
        """Flatten this cache into the tuple shapes `DcConnection.
        sync_persisted_peers()` expects: `(peers, min_peers)`. `channel_kind`
        is always `None` here - Python doesn't track it yet, so a channel
        saved by ferogram-py round-trips without one even if the Rust core
        had recorded it previously."""
        peers: list[tuple] = []
        for uid, ah in self._users.items():
            peers.append((uid, ah, False, False, None, False))
        for cid, ah in self._channels.items():
            peers.append((cid, ah, True, False, None, False))
        for cid in self.channels_min:
            peers.append((cid, 0, True, False, None, False))
        for cid in self._chats:
            peers.append((cid, 0, False, True, None, False))
        for cid, ah in self._communities.items():
            peers.append((cid, ah, False, False, None, True))
        min_peers = [(uid, peer_id, msg_id) for uid, (peer_id, msg_id) in self.min_contexts.items()]
        return peers, min_peers

    def load_persisted(self, peers: list[tuple], min_peers: list[tuple]) -> None:
        """Seed this cache from `DcConnection.get_persisted_peers()` output,
        called once right after connect() so peers resolved in a previous
        run don't need re-resolving. Does not touch `dirty`."""
        for id_, access_hash, is_channel, is_chat, _kind, is_community in peers:
            if is_chat:
                self._chats.add(id_)
            elif is_community:
                self._communities[id_] = access_hash
            elif is_channel:
                if access_hash:
                    self._channels[id_] = access_hash
                else:
                    self.channels_min.add(id_)
            else:
                self._users[id_] = access_hash
        for uid, peer_id, msg_id in min_peers:
            self.min_contexts[uid] = (peer_id, msg_id)

    def get_user(self, user_id: int) -> int | None:
        return self._users.get(user_id)

    def get_channel(self, channel_id: int) -> int | None:
        return self._channels.get(channel_id)

    def get_community(self, community_id: int) -> int | None:
        return self._communities.get(community_id)

    def has_chat(self, chat_id: int) -> bool:
        return chat_id in self._chats

    def has_community(self, community_id: int) -> bool:
        return community_id in self._communities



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
