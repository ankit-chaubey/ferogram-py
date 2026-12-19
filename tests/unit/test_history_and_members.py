# iter_messages, search_messages and the member listing methods.

from __future__ import annotations

import asyncio
import importlib
import logging
import pathlib
import sys
from datetime import datetime, timezone

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import support  # noqa: E402

support.install()

tl = importlib.import_module("ferogram.raw.tl")
SCHEMA = importlib.import_module("ferogram.raw.generated._tl_schema")._SCHEMA
errors = importlib.import_module("ferogram.errors")
Client = importlib.import_module("ferogram.client").Client

USER = {"_": "inputPeerUser", "user_id": 3, "access_hash": 4}
CHANNEL = {"_": "inputPeerChannel", "channel_id": 5, "access_hash": 9}
CHAT = {"_": "inputPeerChat", "chat_id": 6}


def run(coro):
    return asyncio.run(coro)


def raw_message(i):
    return {"_": "message", "id": i, "peer_id": {"_": "peerUser", "user_id": 3}, "date": 1, "message": f"m{i}"}


def make_client(peer=USER, answer=None):
    """`answer(request)` returns the reply to each request."""
    c = Client.__new__(Client)
    c._log = logging.getLogger("ferogram-test")
    c.calls = []

    async def rpc(obj, **_kw):
        tl.serialize(obj, SCHEMA)
        c.calls.append(obj)
        return answer(obj) if answer else {}

    async def resolve_peer(p):
        return peer if p != "bob" else {"_": "inputPeerUser", "user_id": 8, "access_hash": 1}

    c._rpc = rpc
    c._resolve_peer = resolve_peer
    c._populate_cache = lambda r: None
    return c


def collect(agen):
    async def go():
        return [m async for m in agen]
    return run(go())


def history_server(total):
    """A chat with messages 1..total. Understands offset_id, add_offset and limit like Telegram."""
    ids = list(range(total, 0, -1))

    def answer(req):
        older = [i for i in ids if i < req["offset_id"]] if req["offset_id"] else list(ids)
        newer = [i for i in ids if i >= req["offset_id"]] if req["offset_id"] else []
        if req["add_offset"] < 0:
            window = (newer[req["add_offset"]:] + older)[:req["limit"]]
            window = sorted(window, reverse=True)
        else:
            window = older[:req["limit"]]
        return {"_": "messages.messages", "messages": [raw_message(i) for i in window], "users": [], "chats": []}
    return answer


def test_iter_messages_walks_the_whole_chat_in_pages():
    c = make_client(answer=history_server(230))
    got = [m.id for m in collect(c.iter_messages("x"))]
    assert got == list(range(230, 0, -1))
    assert [r["limit"] for r in c.calls] == [100, 100, 100]
    assert [r["offset_id"] for r in c.calls] == [0, 131, 31]


def test_iter_messages_limit_is_positional_and_stops_early():
    c = make_client(answer=history_server(500))
    got = collect(c.iter_messages("x", 120))
    assert len(got) == 120 and got[0].id == 500
    assert [r["limit"] for r in c.calls] == [100, 20]


def test_reverse_goes_from_the_oldest_message_without_duplicates():
    c = make_client(answer=history_server(230))
    got = [m.id for m in collect(c.iter_messages("x", reverse=True))]
    assert got == list(range(1, 231))
    assert c.calls[0]["add_offset"] == -100 and c.calls[0]["offset_id"] == 1


def test_reverse_with_limit():
    c = make_client(answer=history_server(50))
    assert [m.id for m in collect(c.iter_messages("x", 5, reverse=True))] == [1, 2, 3, 4, 5]


def test_filters_use_messages_search():
    c = make_client(answer=lambda r: {"_": "messages.messages", "messages": [], "users": [], "chats": []})
    collect(c.iter_messages("x", search="invoice", from_user="bob", filter="photo", reply_to=77,
                            min_id=5, max_id=900))
    req = c.calls[0]
    assert req["_"] == "messages.search" and req["q"] == "invoice"
    assert req["from_id"] == {"_": "inputPeerUser", "user_id": 8, "access_hash": 1}
    assert req["filter"] == {"_": "inputMessagesFilterPhotos"}
    assert req["top_msg_id"] == 77 and req["min_id"] == 5 and req["max_id"] == 900


def test_plain_iteration_uses_get_history():
    c = make_client(answer=lambda r: {"_": "messages.messages", "messages": [], "users": [], "chats": []})
    collect(c.iter_messages("x", min_id=2))
    assert c.calls[0]["_"] == "messages.getHistory" and c.calls[0]["min_id"] == 2


def test_offset_date_is_sent_once_for_history():
    c = make_client(answer=history_server(150))
    when = datetime(2026, 1, 2, tzinfo=timezone.utc)
    collect(c.iter_messages("x", offset_date=when))
    stamp = int(when.timestamp())
    assert [r["offset_date"] for r in c.calls] == [stamp, 0]


def test_offset_date_is_a_max_date_for_search_and_min_date_in_reverse():
    c = make_client(answer=lambda r: {"_": "messages.messages", "messages": [], "users": [], "chats": []})
    collect(c.iter_messages("x", search="a", offset_date=1000))
    collect(c.iter_messages("x", search="a", offset_date=1000, reverse=True))
    assert (c.calls[0]["max_date"], c.calls[0]["min_date"]) == (1000, 0)
    assert (c.calls[1]["max_date"], c.calls[1]["min_date"]) == (0, 1000)


def test_unknown_filter_is_a_value_error():
    c = make_client()
    with pytest.raises(ValueError, match="unknown message filter"):
        collect(c.iter_messages("x", filter="sticker-ish"))


def test_ids_fetches_exactly_those_messages():
    def answer(req):
        return {"_": "messages.messages", "messages": [raw_message(i["id"]) for i in req["id"] if i["id"] != 2],
                "users": [], "chats": []}
    c = make_client(answer=answer)
    assert [m.id for m in collect(c.iter_messages("x", ids=[1, 2, 3]))] == [1, 3]
    assert c.calls[0]["_"] == "messages.getMessages"
    c = make_client(peer=CHANNEL, answer=answer)
    collect(c.iter_messages("x", ids=4))
    assert c.calls[0]["_"] == "channels.getMessages"


def test_search_messages_is_the_list_form():
    def answer(req):
        return {"_": "messages.messages", "messages": [raw_message(2), raw_message(1)], "users": [], "chats": []}
    c = make_client(answer=answer)
    found = run(c.search_messages("x", "hello", 5, filter="url"))
    assert [m.id for m in found] == [2, 1]
    assert c.calls[0]["q"] == "hello" and c.calls[0]["filter"] == {"_": "inputMessagesFilterUrl"}


def test_search_global_takes_a_filter():
    c = make_client(answer=lambda r: {"_": "messages.messages", "messages": [], "users": [], "chats": []})
    run(c.search_global("x", 5, filter="document"))
    assert c.calls[0]["filter"] == {"_": "inputMessagesFilterDocument"}


def member(i, kind="channelParticipant"):
    return {"_": kind, "user_id": i, "date": 1}


def members_server(total):
    def answer(req):
        page = [member(i) for i in range(req["offset"] + 1, min(total, req["offset"] + req["limit"]) + 1)]
        return {"_": "channels.channelParticipants", "participants": page,
                "users": [{"_": "user", "id": p["user_id"], "first_name": f"u{p['user_id']}"} for p in page],
                "chats": []}
    return answer


def test_iter_participants_pages_of_200():
    c = make_client(peer=CHANNEL, answer=members_server(450))
    got = collect(c.iter_participants("x"))
    assert len(got) == 450 and got[0].user.first_name == "u1"
    assert [r["limit"] for r in c.calls] == [200, 200, 200]
    assert c.calls[0]["channel"] == {"_": "inputChannel", "channel_id": 5, "access_hash": 9}


def test_get_participants_keeps_its_old_shape():
    c = make_client(peer=CHANNEL, answer=members_server(500))
    assert len(run(c.get_participants("x"))) == 200
    assert len(run(c.get_participants("x", 30))) == 30
    assert len(run(c.get_participants("x", None))) == 500


def test_search_uses_the_search_filter():
    c = make_client(peer=CHANNEL, answer=members_server(3))
    run(c.get_participants("x", search="ann"))
    assert c.calls[0]["filter"] == {"_": "channelParticipantsSearch", "q": "ann"}


@pytest.mark.parametrize("name,expected", [
    ("kicked", {"_": "channelParticipantsKicked", "q": ""}),
    ("banned", {"_": "channelParticipantsBanned", "q": ""}),
    ("contacts", {"_": "channelParticipantsContacts", "q": ""}),
    ("admins", {"_": "channelParticipantsAdmins"}),
    ("bots", {"_": "channelParticipantsBots"}),
    ("recent", {"_": "channelParticipantsRecent"}),
])
def test_participant_filters(name, expected):
    c = make_client(peer=CHANNEL, answer=members_server(0))
    run(c.get_participants_filtered("x", name))
    assert c.calls[0]["filter"] == expected


def test_search_with_admins_filter_is_rejected():
    c = make_client(peer=CHANNEL)
    with pytest.raises(ValueError, match="search"):
        run(c.get_participants("x", search="a", filter="admins"))
    with pytest.raises(ValueError, match="unknown participant filter"):
        run(c.get_participants("x", filter="nope"))


def test_users_and_unknown_peers_cannot_be_listed():
    c = make_client(peer=USER)
    with pytest.raises(ValueError, match="groups and channels"):
        run(c.get_participants("x"))


def basic_group_answer(req):
    users = [
        {"_": "user", "id": 1, "first_name": "Ann", "last_name": "Lee"},
        {"_": "user", "id": 2, "first_name": "Bot", "bot": True, "username": "helper_bot"},
        {"_": "user", "id": 3, "first_name": "Cy"},
    ]
    parts = [member(1, "chatParticipantAdmin"), member(2, "chatParticipant"), member(3, "chatParticipantCreator")]
    return {"_": "messages.chatFull", "full_chat": {"participants": {"_": "chatParticipants", "participants": parts}},
            "users": users, "chats": []}


def test_basic_groups_are_read_with_get_full_chat():
    c = make_client(peer=CHAT, answer=basic_group_answer)
    assert [m.user_id for m in run(c.get_participants("x"))] == [1, 2, 3]
    assert c.calls[0] == {"_": "messages.getFullChat", "chat_id": 6}
    assert [m.user_id for m in run(c.get_participants("x", filter="admins"))] == [1, 3]
    assert [m.user_id for m in run(c.get_participants("x", filter="bots"))] == [2]
    assert [m.user_id for m in run(c.get_participants("x", search="lee"))] == [1]
    assert [m.user_id for m in run(c.get_participants("x", 2))] == [1, 2]
    with pytest.raises(ValueError, match="basic groups"):
        run(c.get_participants("x", filter="kicked"))


def test_get_chat_member_in_a_channel():
    def answer(req):
        return {"_": "channels.channelParticipant", "participant": member(8, "channelParticipantAdmin"),
                "users": [{"_": "user", "id": 8, "first_name": "Bob"}], "chats": []}
    c = make_client(peer=CHANNEL, answer=answer)
    found = run(c.get_chat_member("x", "bob"))
    assert found.user_id == 8 and found.is_admin and found.user.first_name == "Bob"
    req = c.calls[0]
    assert req["_"] == "channels.getParticipant" and req["channel"]["_"] == "inputChannel"
    assert req["participant"] == {"_": "inputPeerUser", "user_id": 8, "access_hash": 1}


def test_get_chat_member_returns_none_when_the_user_is_not_in_the_chat():
    def answer(req):
        raise errors.UserNotParticipant("USER_NOT_PARTICIPANT")
    c = make_client(peer=CHANNEL, answer=answer)
    assert run(c.get_chat_member("x", "bob")) is None


def test_get_chat_member_in_a_basic_group():
    c = make_client(peer=CHAT, answer=basic_group_answer)

    async def resolve_peer(p):
        return CHAT if p == "x" else {"_": "inputPeerUser", "user_id": 2, "access_hash": 0}
    c._resolve_peer = resolve_peer
    assert run(c.get_chat_member("x", "u")).user_id == 2
