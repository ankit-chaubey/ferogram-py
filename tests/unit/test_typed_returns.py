from __future__ import annotations

import asyncio

import support

support.install()

from ferogram.client import Client  # noqa: E402
from ferogram.types import ChatMember, ChatType, Dialog, Message, User, UserFull  # noqa: E402


def run(coro):
    return asyncio.run(coro)


def make(rpc, peer=None):
    c = Client(api_id=1, api_hash="x" * 32)
    sent = []

    async def fake(req, **kw):
        sent.append(req)
        return rpc(req) if callable(rpc) else rpc

    async def resolve(p):
        return peer or {"_": "inputPeerUser", "user_id": 5, "access_hash": 1}

    c._rpc, c._resolve_peer = fake, resolve
    c.sent = sent
    return c


def test_get_me_and_users_are_typed():
    c = make([{"_": "user", "id": 7, "first_name": "Ada", "usernames": [{"username": "Ada", "active": True}]}])
    me = run(c.get_me())
    assert isinstance(me, User) and me.id == 7 and c._me_username == "ada"
    c = make([{"_": "user", "id": 1, "first_name": "A"}, {"_": "userEmpty", "id": 2}])
    got = run(c.get_users_by_id([1, 2]))
    assert isinstance(got[0], User) and got[1] is None
    assert run(make([{"_": "user", "id": 1, "first_name": "A"}]).get_user(1)).first_name == "A"


def test_contacts_and_full_user_are_typed():
    c = make({"users": [{"_": "user", "id": 3, "first_name": "B"}]})
    contacts = run(c.get_contacts())
    assert [u.first_name for u in contacts] == ["B"]
    c = make({"full_user": {"id": 3, "about": "hi"}, "users": [], "chats": []})
    full = run(c.get_user_full(3))
    assert isinstance(full, UserFull) and full.about == "hi"


def test_dialogs_carry_a_chat():
    c = make({
        "dialogs": [{"_": "dialog", "peer": {"_": "peerChannel", "channel_id": 9}, "unread_count": 4}],
        "chats": [{"_": "channel", "id": 9, "title": "News", "broadcast": True}],
    })
    d = run(c.get_dialogs(limit=5))[0]
    assert isinstance(d, Dialog) and d.title == "News" and d.unread_count == 4
    assert d.chat.type is ChatType.CHANNEL and d.chat.id == -(1_000_000_000 + 9)


def test_message_lists_are_typed_and_bound():
    page = {"messages": [{"_": "message", "id": 2, "message": "b", "peer_id": {"_": "peerUser", "user_id": 5}},
                         {"_": "messageEmpty", "id": 1}]}
    c = make(page)
    found = run(c.search_messages("x", "q", limit=5))
    assert [m.id for m in found] == [2] and isinstance(found[0], Message) and found[0]._client is c
    assert run(c.get_message("x", 1)) is not None
    assert run(make({"messages": [{"_": "messageEmpty", "id": 1}]}).get_message("x", 1)) is None


def test_get_messages_by_id_picks_the_right_method():
    users = make({"messages": []})
    run(users.get_messages_by_id("x", [1]))
    assert users.sent[0]["_"] == "messages.getMessages"
    channel = make({"messages": []}, peer={"_": "inputPeerChannel", "channel_id": 5, "access_hash": 1})
    run(channel.get_messages_by_id("x", [1]))
    assert channel.sent[0]["_"] == "channels.getMessages"


def test_administrators_are_members_with_users():
    c = make({
        "participants": [{"_": "channelParticipantCreator", "user_id": 1},
                         {"_": "channelParticipantAdmin", "user_id": 2, "rank": "mod"},
                         {"_": "channelParticipant", "user_id": 3}],
        "users": [{"_": "user", "id": 1, "first_name": "Ada", "last_name": "L"}],
    }, peer={"_": "inputPeerChannel", "channel_id": 5, "access_hash": 1})
    admins = run(c.get_chat_administrators("x"))
    assert all(isinstance(a, ChatMember) for a in admins)
    assert [str(a.status) for a in admins] == ["creator", "admin", "member"]
    assert admins[0].user.full_name == "Ada L" and admins[1].user is None


def test_string_enums_print_as_their_value():
    assert f"{ChatType.PRIVATE}" == "private" and str(ChatType.GROUP) == "group"
    assert ChatType.PRIVATE == "private"
