from __future__ import annotations

import asyncio

import pytest
import support

support.install()

from ferogram.client import Client  # noqa: E402
from ferogram.types import (  # noqa: E402
    Authorization,
    BotInfo,
    BroadcastStats,
    Chat,
    ChatType,
    ForumTopic,
    MegagroupStats,
    Message,
    NotifySettings,
    PasswordInfo,
    PollResults,
    SentCode,
    SentCodeType,
)


def run(coro):
    return asyncio.run(coro)


def make(rpc, peer=None):
    c = Client(api_id=1, api_hash="x" * 32)
    sent = []

    async def fake(req, **kw):
        sent.append(req)
        out = rpc(req) if callable(rpc) else rpc
        if isinstance(out, Exception):
            raise out
        return out

    async def resolve(p):
        return peer or {"_": "inputPeerChannel", "channel_id": 5, "access_hash": 1}

    c._rpc, c._resolve_peer = fake, resolve
    c.sent = sent
    return c


def test_sent_code_is_typed():
    raw = {"_": "auth.sentCode", "phone_code_hash": "h", "timeout": 60,
           "type": {"_": "auth.sentCodeTypeApp"}, "next_type": {"_": "auth.sentCodeTypeSms"}}
    code = SentCode.from_tl(raw, "+1")
    assert code.type is SentCodeType.APP and code.next_type is SentCodeType.SMS
    assert (code.phone_number, code.phone_code_hash, code.timeout) == ("+1", "h", 60)
    assert not code.authorized and str(code.type) == "app"
    done = SentCode.from_tl({"_": "auth.sentCodeSuccess"})
    assert done.authorized and done.type is SentCodeType.UNKNOWN and done.next_type is None


def test_sign_in_returns_password_info_when_2fa_is_needed():
    code = SentCode("+1", "h", SentCodeType.SMS, None, None, False)

    def rpc(req):
        if req["_"] == "auth.signIn":
            return {"_": "rpc_error", "error_message": "SESSION_PASSWORD_NEEDED"}
        return {"_": "account.password", "hint": "pet", "has_recovery": True}

    info = run(make(rpc).sign_in(code, "123"))
    assert isinstance(info, PasswordInfo) and info.hint == "pet" and info.has_recovery
    assert run(make({"_": "auth.authorization"}).sign_in(code, "123")) is None


def test_authorizations_and_settings_are_typed():
    c = make({"authorizations": [{"_": "authorization", "hash": 1, "device_model": "Pixel", "current": True}]})
    auths = run(c.get_authorizations())
    assert isinstance(auths[0], Authorization)
    c = make({"_": "peerNotifySettings", "mute_until": 5})
    assert isinstance(run(c.get_notify_settings("x")), NotifySettings)


def test_common_chats_and_forum_topics_are_typed():
    c = make({"chats": [{"_": "channel", "id": 9, "title": "N", "megagroup": True}]})
    chats = run(c.get_common_chats(3))
    assert isinstance(chats[0], Chat) and chats[0].type is ChatType.SUPERGROUP
    c = make({"topics": [{"_": "forumTopic", "id": 4, "title": "General"}]})
    topics = run(c.get_forum_topics("x"))
    assert isinstance(topics[0], ForumTopic) and topics[0].title == "General"


def test_stats_and_bot_info_are_typed():
    assert isinstance(run(make({"_": "stats.broadcastStats"}).get_broadcast_stats("x")), BroadcastStats)
    assert isinstance(run(make({"_": "stats.megagroupStats"}).get_megagroup_stats("x")), MegagroupStats)
    assert isinstance(run(make({"name": "Bot", "about": "a"}).get_bot_info()), BotInfo)


def test_created_and_joined_chats_come_back_as_chat():
    result = {"_": "updates", "updates": [], "chats": [
        {"_": "chat", "id": 3, "title": "old"}, {"_": "channel", "id": 8, "title": "New", "megagroup": True}]}
    created = run(make(result).create_channel("New", broadcast=False))
    assert isinstance(created, Chat) and created.title == "New" and created.id == -(1_000_000_000 + 8)
    wrapped = {"_": "messages.invitedUsers", "updates": {"_": "updates", "chats": [{"_": "chat", "id": 3, "title": "G"}]}}
    assert run(make(wrapped).create_group("G", [1])).id == -3
    joined = run(make({"_": "updates", "chats": [{"_": "channel", "id": 8, "title": "J"}]}).join_invite_link("https://t.me/+abc"))
    assert joined.title == "J"
    with pytest.raises(RuntimeError, match="did not return"):
        run(make({"_": "updates", "chats": []}).create_group("G", [1]))


def test_join_chat_by_username_returns_the_chat():
    c = make({"_": "updates", "chats": [{"_": "channel", "id": 8, "title": "Pub"}]})
    assert run(c.join_chat("@pub")).title == "Pub"
    web = make({"_": "messages.chatInviteJoinResultWebView"})
    assert run(web.join_chat("@pub")) is None


def test_poll_results_are_typed():
    c = make({"_": "updates", "updates": [{"_": "updateMessagePoll", "poll_id": 7, "results": {
        "total_voters": 5, "results": [{"option": b"0", "voters": 3, "chosen": True, "correct": True},
                                       {"option": b"1", "voters": 2}]}}]})
    res = run(c.get_poll_results("x", 1))
    assert isinstance(res, PollResults) and res.poll_id == 7 and res.total_voters == 5
    assert [(a.option, a.voters, a.chosen) for a in res.answers] == [(b"0", 3, True), (b"1", 2, False)]
    assert run(make({"_": "updates", "updates": []}).get_poll_results("x", 1)) is None


def test_invoice_and_rich_message_return_messages():
    short = {"_": "updateShortSentMessage", "id": 9, "date": 1}
    inv = run(make(short).send_invoice("x", "T", "D", "p", "XTR", [{"label": "a", "amount": 1}], "tok"))
    assert isinstance(inv, Message) and inv.id == 9
    rich = run(make(short).send_rich_message("x", "# hi"))
    assert isinstance(rich, Message) and rich.id == 9
