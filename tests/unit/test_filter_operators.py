from __future__ import annotations

import asyncio
import types

import support

support.install()

from ferogram import filters  # noqa: E402
from ferogram.filters import Filter, create, passes  # noqa: E402


def msg(text="hi", chat_id=1, sender_id=2, out=False):
    inner = types.SimpleNamespace(text=text, chat_id=chat_id, sender_id=sender_id, out=out)
    return types.SimpleNamespace(message=inner)


def test_operators():
    m = msg("/start")
    assert (filters.private & filters.command("start"))(m)
    assert not (filters.group | filters.channel)(m)
    assert (~filters.group)(m)
    assert (filters.group | filters.text)(m)


def test_plain_callables_mix_in():
    assert (filters.text & (lambda m: True))(msg())
    assert ((lambda m: True) & filters.text)(msg())


def test_legacy_combinators():
    assert filters.and_(filters.text, filters.private)(msg())
    assert filters.not_(filters.group)(msg())
    assert filters.AND is filters.and_


def test_async_filters():
    async def is_admin(m):
        return m.message.sender_id == 2

    f = filters.private & create(is_admin)
    assert asyncio.run(f(msg()))
    assert not asyncio.run(f(msg(sender_id=3)))
    assert asyncio.run((~create(is_admin))(msg(sender_id=3)))
    assert asyncio.run(passes([filters.text, create(is_admin)], msg()))
    assert not asyncio.run(passes([filters.text, create(is_admin)], msg(sender_id=3)))


def test_short_circuit_skips_later_filters():
    calls = []
    never = create(lambda m: calls.append(1) or True)
    assert not (filters.group & never)(msg())
    assert not calls


def test_repr_and_type():
    f = filters.private & ~filters.text
    assert isinstance(f, Filter)
    assert "private" in repr(f) and "text" in repr(f)


def test_dispatch_awaits_async_filters():
    from ferogram.client import Client

    hits = []

    async def gate(m):
        return m.message.text == "go"

    async def run():
        c = Client.__new__(Client)
        c._handlers = {"message": {0: []}}
        c._handler_groups_sorted = {}
        c._log = types.SimpleNamespace(error=lambda *a, **k: hits.append("err"))

        async def handler(client, update):
            hits.append(update.message.text)

        c._handlers["message"][0].append((handler, [filters.private & create(gate)]))
        await c._dispatch("message", msg("no"))
        await c._dispatch("message", msg("go"))

    asyncio.run(run())
    assert hits == ["go"]
