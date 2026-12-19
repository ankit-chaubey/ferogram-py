# Methods that send or change a message return it.

from __future__ import annotations

import asyncio
import importlib
import logging
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import support  # noqa: E402

support.install()

tl = importlib.import_module("ferogram.raw.tl")
SCHEMA = importlib.import_module("ferogram.raw.generated._tl_schema")._SCHEMA
Client = importlib.import_module("ferogram.client").Client

PEER = {"_": "inputPeerUser", "user_id": 3, "access_hash": 4}


def run(coro):
    return asyncio.run(coro)


def raw(i, text=""):
    return {"_": "message", "id": i, "peer_id": {"_": "peerUser", "user_id": 3}, "date": 1, "message": text}


def updates(*items):
    return {"_": "updates", "updates": list(items), "users": [], "chats": []}


def make_client(answer):
    c = Client.__new__(Client)
    c.parse_mode = None
    c._log = logging.getLogger("ferogram-test")
    c.calls = []

    async def rpc(obj, **_kw):
        tl.serialize(obj, SCHEMA)
        c.calls.append(obj)
        return answer

    async def resolve_peer(_peer):
        return PEER

    c._rpc = rpc
    c._resolve_peer = resolve_peer
    c._populate_cache = lambda r: None
    return c


def sent(i=7):
    return updates({"_": "updateNewMessage", "message": raw(i)})


def test_send_to_self_returns_the_message():
    c = make_client(sent(9))
    msg = run(c.send_to_self("note", silent=True))
    assert msg.id == 9 and c.calls[0]["silent"] is True


def test_send_dice_returns_the_message_and_takes_options():
    c = make_client(sent())
    msg = run(c.send_dice("x", "🎯", reply_to=5, silent=True))
    req = c.calls[0]
    assert msg.id == 7 and req["media"] == {"_": "inputMediaDice", "emoticon": "🎯"}
    assert req["reply_to"]["reply_to_msg_id"] == 5 and req["silent"] is True


def test_send_poll_returns_the_message():
    c = make_client(sent())
    msg = run(c.send_poll("x", "Q?", ["a", "b"], reply_to=2))
    assert msg.id == 7 and c.calls[0]["media"]["_"] == "inputMediaPoll"
    assert c.calls[0]["reply_to"]["reply_to_msg_id"] == 2


def test_edit_message_returns_the_edited_message():
    c = make_client(updates({"_": "updateEditMessage", "message": raw(5, "new")}))
    msg = run(c.edit_message("x", 5, "new"))
    assert msg.id == 5 and msg.text == "new"


def test_edit_message_in_a_channel():
    c = make_client(updates({"_": "updateEditChannelMessage", "message": raw(5, "new")}))
    assert run(c.edit_message("x", 5, "new")).text == "new"


def test_edit_message_without_an_update_still_returns_a_message():
    c = make_client({"_": "updates", "updates": [], "users": [], "chats": []})
    msg = run(c.edit_message("x", 5, "new"))
    assert msg.id == 5 and msg.text == "new"


def test_edit_ignores_updates_for_other_messages():
    c = make_client(updates({"_": "updateEditMessage", "message": raw(6, "other")}))
    assert run(c.edit_message("x", 5, "new")).text == "new"


def test_forward_messages_returns_the_new_messages_in_order():
    c = make_client(updates(
        {"_": "updateNewMessage", "message": raw(12)},
        {"_": "updateNewMessage", "message": raw(11)},
    ))
    out = run(c.forward_messages("dest", "src", [1, 2], drop_author=True))
    assert [m.id for m in out] == [11, 12]
    assert c.calls[0]["drop_author"] is True


def test_message_edit_and_forward_to_return_messages():
    c = make_client(updates({"_": "updateEditMessage", "message": raw(5, "new")}))
    msg = importlib.import_module("ferogram.types").Message.from_tl(raw(5, "old"))
    msg._client = c
    assert run(msg.edit("new")).text == "new"
    c2 = make_client(sent(20))
    msg._client = c2
    assert run(msg.forward_to("dest")).id == 20
