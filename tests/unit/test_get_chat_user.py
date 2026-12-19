# get_chat on a user peer returns a Chat built from the user.

from __future__ import annotations

import asyncio
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import support  # noqa: E402

support.install()

from ferogram.client import Client  # noqa: E402
from ferogram.raw.peer_cache import PeerCache  # noqa: E402
from ferogram.types import ChatType  # noqa: E402


def test_get_chat_for_a_user():
    c = Client.__new__(Client)
    c._peer_cache = PeerCache()

    async def rpc(obj, **_kw):
        return [{"_": "user", "id": 5, "first_name": "Bob", "last_name": "Ray", "username": "bob", "access_hash": 1}]

    async def resolve_peer(_peer):
        return {"_": "inputPeerUser", "user_id": 5, "access_hash": 1}

    c._rpc = rpc
    c._resolve_peer = resolve_peer
    chat = asyncio.run(c.get_chat("bob"))
    assert chat.id == 5 and chat.title == "Bob Ray" and chat.username == "bob"
    assert chat.type is ChatType.PRIVATE


def test_get_chat_for_an_unknown_user():
    c = Client.__new__(Client)
    c._peer_cache = PeerCache()

    async def rpc(obj, **_kw):
        return [{"_": "userEmpty", "id": 5}]

    async def resolve_peer(_peer):
        return {"_": "inputPeerUser", "user_id": 5, "access_hash": 1}

    c._rpc = rpc
    c._resolve_peer = resolve_peer
    assert asyncio.run(c.get_chat("bob")) is None
