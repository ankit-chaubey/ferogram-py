from __future__ import annotations

import asyncio

import pytest
import support

support.install()

from ferogram import errors  # noqa: E402
from ferogram._internal import _inline_message_id_to_tl  # noqa: E402
from ferogram.types import ChatAction, ChatType, ParseMode  # noqa: E402
from ferogram.types.inline import InlineMessageId  # noqa: E402
from ferogram.updates import UserStatus, wrap_update  # noqa: E402


def test_parse_mode_accepts_aliases():
    assert ParseMode("md") is ParseMode.MARKDOWN
    assert ParseMode("Markdown") is ParseMode.MARKDOWN
    assert ParseMode("HTML") is ParseMode.HTML
    assert ParseMode.HTML == "html"
    with pytest.raises(ValueError):
        ParseMode("bbcode")


def test_client_resolves_parse_mode():
    from ferogram.client import Client

    c = Client.__new__(Client)
    c.parse_mode = "md"
    assert c._resolve_pm(None) is ParseMode.MARKDOWN
    assert c._resolve_pm("html") is ParseMode.HTML
    c.parse_mode = None
    assert c._resolve_pm(None) is None and c._resolve_pm("none") is None


def test_error_classes_by_name_and_code():
    e = errors.RpcError.from_runtime(RuntimeError("rpc error 400 PEER_ID_INVALID"))
    assert isinstance(e, errors.PeerIdInvalid) and isinstance(e, errors.BadRequest)
    assert e.name == "PEER_ID_INVALID" and e.code == 400
    e = errors.RpcError.from_runtime(RuntimeError("rpc error 400 SOMETHING_NEW"))
    assert type(e) is errors.BadRequest
    e = errors.RpcError.from_runtime(RuntimeError("rpc error 401 AUTH_KEY_UNREGISTERED"))
    assert isinstance(e, errors.AuthKeyUnregistered) and isinstance(e, errors.Unauthorized)
    e = errors.RpcError.from_runtime(RuntimeError("rpc error 420 FLOOD_WAIT_7"))
    assert isinstance(e, errors.FloodWait) and e.seconds == 7
    assert isinstance(e, errors.RpcError)


def test_retry_flood(monkeypatch):
    slept = []

    async def fake_sleep(n):
        slept.append(n)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    calls = []

    async def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise errors.FloodWait("x", 420, "FLOOD_WAIT", 2)
        return "ok"

    assert asyncio.run(errors.retry_flood(flaky)) == "ok"
    assert slept == [3, 3]

    async def always():
        raise errors.FloodWait("x", 420, "FLOOD_WAIT", 999)

    with pytest.raises(errors.FloodWait):
        asyncio.run(errors.retry_flood(always, max_wait=10))


def test_inline_message_id_roundtrip():
    for d in (
        {"_": "inputBotInlineMessageID", "dc_id": 2, "id": 5, "access_hash": 7},
        {"_": "inputBotInlineMessageID64", "dc_id": 4, "owner_id": 9, "id": 5, "access_hash": 7},
    ):
        assert _inline_message_id_to_tl(InlineMessageId.from_tl(d)) == d


def test_inline_query_is_typed():
    q = wrap_update("inline_query", {
        "query_id": 1, "user_id": 2, "query": "cat", "offset": "",
        "peer_type": {"_": "inlineQueryPeerTypeMegagroup"}, "geo": {"_": "geoPoint", "lat": 1.5, "long": 2.5},
    })
    assert q.chat_type is ChatType.SUPERGROUP and q.location == (1.5, 2.5)
    assert wrap_update("inline_query", {"query_id": 1}).chat_type is None


def test_callback_query_chat_id():
    q = wrap_update("callback_query", {"query_id": 1, "user_id": 2, "msg_id": 8,
                                       "peer": {"_": "peerChannel", "channel_id": 3}})
    assert q.chat_id == -(1_000_000_000 + 3) and q.message_id == 8
    private = wrap_update("callback_query", {"query_id": 1, "user_id": 2, "msg_id": 8})
    assert private.chat_id == 2


def test_status_and_action_enums():
    s = wrap_update("user_status", {"user_id": 1, "status": {"_": "userStatusOffline", "was_online": 99}})
    assert s.status is UserStatus.Status.OFFLINE and s.until == 99 and not s.online
    a = wrap_update("chat_action", {"channel_id": 3, "from_id": {"_": "peerUser", "user_id": 6},
                                    "action": {"_": "sendMessageRecordVideoAction"}})
    assert a.action is ChatAction.RECORD_VIDEO and a.user_id == 6
    assert a.chat_id == -(1_000_000_000 + 3)
    assert wrap_update("chat_action", {"action": {"_": "sendMessageGamePlayAction"}}).action is None


def test_participant_actions():
    P = wrap_update("participant_update", {}).Action
    joined = wrap_update("participant_update", {"channel_id": 1, "user_id": 2,
                         "new_participant": {"_": "channelParticipant", "user_id": 2},
                         "invite": {"link": "https://t.me/+x"}})
    assert joined.action is P.JOINED and joined.invite_link == "https://t.me/+x"
    promoted = wrap_update("participant_update", {
        "prev_participant": {"_": "channelParticipant"}, "new_participant": {"_": "channelParticipantAdmin"}})
    assert promoted.action is P.PROMOTED and promoted.new_member.is_admin
    banned = wrap_update("participant_update", {
        "prev_participant": {"_": "channelParticipant"}, "new_participant": {"_": "channelParticipantBanned"}})
    assert banned.action is P.BANNED


def test_reaction_poll_boost_and_payments_are_typed():
    r = wrap_update("message_reaction", {
        "peer": {"_": "peerUser", "user_id": 2}, "msg_id": 4, "actor": {"_": "peerUser", "user_id": 7},
        "old_reactions": [], "new_reactions": [{"_": "reactionEmoji", "emoticon": "x"},
                                                {"_": "reactionCustomEmoji", "document_id": 5}]})
    assert r.message_id == 4 and r.actor_id == 7 and r.new_reactions == ["x", "custom:5"]
    b = wrap_update("chat_boost", {"peer": {"_": "peerChannel", "channel_id": 3},
                                   "boost": {"user_id": 9, "date": 1, "expires": 2, "gift": True}})
    assert b.chat_id == -(1_000_000_000 + 3) and b.is_gift and b.multiplier == 1
    s = wrap_update("shipping_query", {"query_id": 1, "user_id": 2,
                                       "shipping_address": {"city": "Delhi", "country_iso2": "IN"}})
    assert s.shipping_address.city == "Delhi"


def test_unbound_update_raises_clear_error():
    q = wrap_update("callback_query", {"query_id": 1})
    with pytest.raises(RuntimeError, match="isn't bound"):
        asyncio.run(q.answer())
