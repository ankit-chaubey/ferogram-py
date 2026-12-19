# Strings that name a peer: usernames, t.me links, tg:// links and phone numbers.

from __future__ import annotations

import asyncio
import importlib
import pathlib
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import support  # noqa: E402

support.install()

resolve = importlib.import_module("ferogram.raw.resolve")
PeerCache = importlib.import_module("ferogram.raw.peer_cache").PeerCache
Client = importlib.import_module("ferogram.client").Client

BOB = {"_": "contacts.resolvedPeer", "peer": {"_": "peerUser", "user_id": 5},
       "users": [{"id": 5, "access_hash": 55}], "chats": []}
NEWS = {"_": "contacts.resolvedPeer", "peer": {"_": "peerChannel", "channel_id": 9},
        "users": [], "chats": [{"_": "channel", "id": 9, "access_hash": 99}]}


def run(coro):
    return asyncio.run(coro)


def fake_client(answer=BOB):
    calls = []

    async def rpc(obj, **_kw):
        calls.append(obj)
        return answer

    return SimpleNamespace(_rpc=rpc, _peer_cache=PeerCache(), calls=calls)


BOB_PEER = {"_": "inputPeerUser", "user_id": 5, "access_hash": 55}


@pytest.mark.parametrize("text", [
    "@bob", "bob", "https://t.me/bob", "http://t.me/bob", "t.me/bob", "telegram.me/bob",
    "https://t.me/bob/123", "https://t.me/bob?start=x", "https://t.me/s/bob", "tg://resolve?domain=bob",
])
def test_username_forms_resolve_to_the_same_peer(text):
    c = fake_client()
    assert run(resolve.resolve_peer(c, text)) == BOB_PEER
    assert c.calls == [{"_": "contacts.resolveUsername", "username": "bob"}]


def test_channel_username():
    c = fake_client(NEWS)
    peer = run(resolve.resolve_peer(c, "https://t.me/news/77"))
    assert peer == {"_": "inputPeerChannel", "channel_id": 9, "access_hash": 99}


def test_private_channel_message_link_uses_the_id():
    c = fake_client()
    c._peer_cache.store_channel(1234, 88)
    peer = run(resolve.resolve_peer(c, "https://t.me/c/1234/56"))
    assert peer == {"_": "inputPeerChannel", "channel_id": 1234, "access_hash": 88}
    assert c.calls == []


@pytest.mark.parametrize("text", ["https://t.me/+AbCdEf", "t.me/joinchat/AbCdEf"])
def test_invite_links_say_what_to_do(text):
    with pytest.raises(ValueError, match="join_invite_link"):
        run(resolve.resolve_peer(fake_client(), text))


@pytest.mark.parametrize("text", ["+1 (555) 123-4567", "15551234567", "+15551234567"])
def test_phone_numbers(text):
    c = fake_client()
    assert run(resolve.resolve_peer(c, text)) == BOB_PEER
    assert c.calls == [{"_": "contacts.resolvePhone", "phone": text_digits(text)}]


def text_digits(text):
    return "".join(ch for ch in text if ch.isdigit())


def test_tg_user_link_uses_the_id():
    c = fake_client()
    c._peer_cache.store_user(77, 7)
    peer = run(resolve.resolve_peer(c, "tg://user?id=77"))
    assert peer == {"_": "inputPeerUser", "user_id": 77, "access_hash": 7}


def test_unsupported_tg_link():
    with pytest.raises(ValueError, match="tg://resolve"):
        run(resolve.resolve_peer(fake_client(), "tg://settings"))


def test_me_still_works_without_a_request():
    c = fake_client()
    assert run(resolve.resolve_peer(c, "me")) == {"_": "inputPeerSelf"}
    assert c.calls == []


def test_usernames_are_cached_and_case_insensitive():
    c = fake_client()
    run(resolve.resolve_peer(c, "@Bob"))
    run(resolve.resolve_peer(c, "https://t.me/bob"))
    run(resolve.resolve_peer(c, "BOB"))
    assert len(c.calls) == 1


def test_cache_entries_expire(monkeypatch):
    c = fake_client()
    now = [1000.0]
    monkeypatch.setattr(resolve.time, "monotonic", lambda: now[0])
    run(resolve.resolve_peer(c, "bob"))
    now[0] += resolve._USERNAME_TTL + 1
    run(resolve.resolve_peer(c, "bob"))
    assert len(c.calls) == 2


def test_failed_lookups_are_not_cached():
    c = fake_client(answer={"_": "contacts.resolvedPeer", "peer": {}})
    for _ in range(2):
        with pytest.raises(ValueError, match="username 'ghost'"):
            run(resolve.resolve_peer(c, "ghost"))
    assert len(c.calls) == 2


def entity_client(peers):
    c = Client.__new__(Client)

    async def resolve_peer(peer):
        return peers[peer]

    async def get_me():
        return "me-user"

    async def get_user(uid):
        return f"user-{uid}"

    async def get_chat(input_peer):
        return f"chat-{input_peer['_']}"

    c._resolve_peer = resolve_peer
    c.get_me = get_me
    c.get_user = get_user
    c.get_chat = get_chat
    return c


def test_get_entity_returns_users_and_chats():
    c = entity_client({
        "me": {"_": "inputPeerSelf"},
        "bob": {"_": "inputPeerUser", "user_id": 5, "access_hash": 1},
        "news": {"_": "inputPeerChannel", "channel_id": 9, "access_hash": 2},
    })
    assert run(c.get_entity("me")) == "me-user"
    assert run(c.get_entity("bob")) == "user-5"
    assert run(c.get_entity("news")) == "chat-inputPeerChannel"
    assert run(c.get_entity(["news", "bob"])) == ["chat-inputPeerChannel", "user-5"]
