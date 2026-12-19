# Pressing buttons, asking bots for inline results and copying messages.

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
types = importlib.import_module("ferogram.types")

CHAT = {"_": "inputPeerUser", "user_id": 3, "access_hash": 4}
BOT = {"_": "inputPeerUser", "user_id": 8, "access_hash": 9}


def run(coro):
    return asyncio.run(coro)


def raw_message(i, markup=None):
    d = {"_": "message", "id": i, "peer_id": {"_": "peerUser", "user_id": 3}, "date": 1, "message": "hi"}
    if markup:
        d["reply_markup"] = markup
    return d


def sent(i=7):
    return {"_": "updates", "updates": [{"_": "updateNewMessage", "message": raw_message(i)}], "users": [], "chats": []}


def make_client(answer):
    c = Client.__new__(Client)
    c.parse_mode = None
    c._log = logging.getLogger("ferogram-test")
    c.calls = []

    async def rpc(obj, **_kw):
        tl.serialize(obj, SCHEMA)
        c.calls.append(obj)
        return answer(obj) if callable(answer) else answer

    async def resolve_peer(peer):
        if peer == "a channel":
            return {"_": "inputPeerChannel", "channel_id": 5, "access_hash": 6}
        return BOT if peer == "@bot" else CHAT

    c._rpc = rpc
    c._resolve_peer = resolve_peer
    c._populate_cache = lambda r: None
    return c


# callback answers

def test_request_callback_answer():
    answer = {"_": "messages.botCallbackAnswer", "alert": True, "message": "done", "url": "https://x.y", "cache_time": 5}
    c = make_client(answer)
    got = run(c.request_callback_answer("x", 12, "page:2"))
    assert c.calls[0] == {"_": "messages.getBotCallbackAnswer", "peer": CHAT, "msg_id": 12, "data": b"page:2"}
    assert (got.message, got.alert, got.url, got.cache_time) == ("done", True, "https://x.y", 5)


def test_request_callback_answer_for_a_game_button():
    c = make_client({"_": "messages.botCallbackAnswer", "cache_time": 0})
    got = run(c.request_callback_answer("x", 12, game=True))
    assert c.calls[0]["game"] is True and "data" not in c.calls[0]
    assert got.message is None and got.alert is False


# inline results

RESULTS = {
    "_": "messages.botResults", "query_id": 55, "next_offset": "2", "cache_time": 30, "users": [],
    "results": [
        {"_": "botInlineResult", "id": "a", "type": "article", "title": "First", "send_message": {"_": "botInlineMessageText", "message": "x"}},
        {"_": "botInlineResult", "id": "b", "type": "gif", "description": "d", "url": "https://u",
         "send_message": {"_": "botInlineMessageText", "message": "y"}},
    ],
}


def inline_client():
    def answer(req):
        return sent(21) if req["_"] == "messages.sendInlineBotResult" else RESULTS
    return make_client(answer)


def test_get_inline_bot_results_builds_the_request_and_the_result_list():
    c = inline_client()
    results = run(c.get_inline_bot_results("@bot", "cats", "x", offset="1", location=(1.5, 2.5)))
    req = c.calls[0]
    assert req["bot"] == {"_": "inputUser", "user_id": 8, "access_hash": 9}
    assert req["peer"] == CHAT and req["query"] == "cats" and req["offset"] == "1"
    assert req["geo_point"] == {"_": "inputGeoPoint", "lat": 1.5, "long": 2.5}
    assert results.query_id == 55 and results.next_offset == "2" and not results.gallery
    assert len(results) == 2 and results[1].url == "https://u" and [r.id for r in results] == ["a", "b"]


def test_query_without_a_chat_uses_an_empty_peer():
    c = inline_client()
    run(c.get_inline_bot_results("@bot", "cats"))
    assert c.calls[0]["peer"] == {"_": "inputPeerEmpty"}


def test_inline_results_send():
    c = inline_client()
    results = run(c.get_inline_bot_results("@bot", "cats", "x"))
    msg = run(results.send(1, silent=True))
    req = c.calls[1]
    assert (req["_"], req["query_id"], req["id"], req["peer"]) == ("messages.sendInlineBotResult", 55, "b", CHAT)
    assert req["silent"] is True and msg.id == 21
    run(results.send("a", peer="x", hide_via=True))
    assert c.calls[2]["id"] == "a" and c.calls[2]["hide_via"] is True


def test_inline_results_send_needs_a_peer():
    c = inline_client()
    results = run(c.get_inline_bot_results("@bot", "cats"))
    with pytest.raises(ValueError, match="peer"):
        run(results.send())


def test_the_bot_must_be_a_user():
    c = make_client(RESULTS)
    with pytest.raises(ValueError, match="user"):
        run(c.get_inline_bot_results("a channel", "cats"))


def test_send_inline_bot_result_options():
    c = make_client(sent(30))
    msg = run(c.send_inline_bot_result("x", 55, "a", reply_to=4, schedule_date=99, clear_draft=True))
    req = c.calls[0]
    assert req["reply_to"]["reply_to_msg_id"] == 4 and req["schedule_date"] == 99 and req["clear_draft"] is True
    assert msg.id == 30


# Message.click

def button(text, kind):
    return {"_": "keyboardInlineButton", "text": text, "type": kind}


MARKUP = {"_": "replyInlineMarkup", "rows": [
    {"_": "keyboardInlineButtonRow", "buttons": [
        button("Yes", {"_": "inlineButtonTypeCallback", "data": b"yes"}),
        button("No", {"_": "inlineButtonTypeCallback", "data": b"no"}),
    ]},
    {"_": "keyboardInlineButtonRow", "buttons": [
        button("Site", {"_": "inlineButtonTypeUrl", "url": "https://example.com"}),
        button("Copy", {"_": "inlineButtonTypeCopy", "copy_text": "code"}),
        button("Play", {"_": "inlineButtonTypeGame"}),
        button("Secret", {"_": "inlineButtonTypeCallback", "data": b"s", "requires_password": True}),
        button("Pay", {"_": "inlineButtonTypeBuy"}),
    ]},
]}


def bound_message(c, markup=MARKUP):
    msg = types.Message.from_tl(raw_message(5, markup))
    msg._client = c
    return msg


def click_client():
    return make_client(lambda req: sent(40) if req["_"] == "messages.sendMessage"
                       else {"_": "messages.botCallbackAnswer", "message": "ok", "cache_time": 0})


def test_click_picks_a_button_by_index_position_text_or_data():
    c = click_client()
    msg = bound_message(c)
    run(msg.click())
    run(msg.click(1))
    run(msg.click((0, 0)))
    run(msg.click("No"))
    run(msg.click(data="yes"))
    assert [x["data"] for x in c.calls] == [b"yes", b"no", b"yes", b"no", b"yes"]
    assert all(x["msg_id"] == 5 and x["peer"] == CHAT for x in c.calls)


def test_click_returns_what_fits_the_button():
    c = click_client()
    msg = bound_message(c)
    assert run(msg.click("Yes")).message == "ok"
    assert run(msg.click("Site")) == "https://example.com"
    assert run(msg.click("Copy")) == "code"
    run(msg.click("Play"))
    assert c.calls[-1]["game"] is True


def test_click_refuses_what_it_cannot_press():
    c = click_client()
    msg = bound_message(c)
    with pytest.raises(ValueError, match="2FA"):
        run(msg.click("Secret"))
    with pytest.raises(ValueError, match="inlineButtonTypeBuy"):
        run(msg.click("Pay"))
    with pytest.raises(ValueError, match="no button with the text"):
        run(msg.click("Maybe"))
    with pytest.raises(ValueError, match="no button at"):
        run(msg.click(20))
    with pytest.raises(ValueError, match="no button at"):
        run(msg.click((5, 0)))
    with pytest.raises(ValueError, match="callback data"):
        run(msg.click(data=b"nope"))
    with pytest.raises(ValueError, match="no buttons"):
        run(bound_message(c, markup=None).click())


def test_click_on_a_reply_keyboard_sends_the_text():
    c = click_client()
    markup = {"_": "replyKeyboardMarkup", "rows": [
        {"_": "keyboardButtonRow", "buttons": [{"_": "keyboardButton", "text": "Menu", "type": {"_": "buttonTypeDefault"}}]},
    ]}
    sent_msg = run(bound_message(c, markup).click("Menu"))
    assert c.calls[0]["message"] == "Menu" and sent_msg.id == 40


# Message.copy

def test_copy_forwards_without_the_author():
    c = make_client(sent(50))
    msg = bound_message(c, None)
    copied = run(msg.copy("dest", silent=True))
    req = c.calls[0]
    assert req["_"] == "messages.forwardMessages" and req["drop_author"] is True and req["silent"] is True
    assert req["id"] == [5] and copied.id == 50
