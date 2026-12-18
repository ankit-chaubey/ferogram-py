# Copyright (c) Ankit Chaubey <ankitchaubey.dev@gmail.com>
# SPDX-License-Identifier: MIT OR Apache-2.0


from __future__ import annotations

import asyncio
import re
from typing import Awaitable, Callable, TypeVar

T = TypeVar("T")

_NAME = re.compile(r"\b([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)\b")
_CODE = re.compile(r"\b([1-5]\d\d)\b")
_VALUE = re.compile(r"\(value: (\d+)\)")
_FLOOD = ("FLOOD_WAIT", "FLOOD_PREMIUM_WAIT", "SLOWMODE_WAIT", "FLOOD_TEST_PHONE_WAIT")


class RpcError(RuntimeError):
    """Base class of errors returned by Telegram.

    `code` is the numeric error code, `name` the error name such as
    `"PEER_ID_INVALID"`, and `value` the number in errors like `FLOOD_WAIT_30`.
    Subclasses are `BadRequest`, `Unauthorized`, `Forbidden`, `NotAcceptable`,
    `ServerError` and `FloodWait`. Catch the subclass you care about and fall
    back to `RpcError`.
    """
    def __init__(self, message: str, code: int | None = None,
                 name: str = "", value: int | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.name = name
        self.value = value

    @classmethod
    def from_runtime(cls, exc: BaseException) -> RuntimeError:
        msg = str(exc)
        m = _NAME.search(msg)
        if m is None:
            return exc if isinstance(exc, RuntimeError) else RuntimeError(msg)
        token = m.group(1)
        name, value = token, None
        tail = re.match(r"^(.*)_(\d+)$", token)
        if tail:
            name, value = tail.group(1), int(tail.group(2))
        v = _VALUE.search(msg)
        if v:
            value = int(v.group(1))
        c = _CODE.search(msg)
        code = int(c.group(1)) if c else None
        if name in _FLOOD:
            return FloodWait(msg, code, name, value)
        kind = _BY_NAME.get(name) or _BY_CODE.get(code) or cls
        return kind(msg, code, name, value)


class BadRequest(RpcError): ...
class Unauthorized(RpcError): ...
class Forbidden(RpcError): ...
class NotAcceptable(RpcError): ...
class ServerError(RpcError): ...


class FloodWait(RpcError):
    """Telegram asked the client to wait before retrying.

    `seconds` is how long. Waits up to the client's `flood_sleep_threshold` are
    slept through automatically, so you only see this for longer ones. Slow mode
    waits are reported the same way. See `retry_flood()` for a retry helper.
    """

    @property
    def seconds(self) -> int:
        """How long to wait, in seconds."""
        return self.value or 0


class PeerIdInvalid(BadRequest): ...
class UsernameNotOccupied(BadRequest): ...
class UsernameInvalid(BadRequest): ...
class MessageIdInvalid(BadRequest): ...
class MessageNotModified(BadRequest): ...
class MessageEmpty(BadRequest): ...
class ChatAdminRequired(BadRequest): ...
class UserNotParticipant(BadRequest): ...
class AuthKeyUnregistered(Unauthorized): ...
class SessionRevoked(Unauthorized): ...
class SessionExpired(Unauthorized): ...
class SessionPasswordNeeded(Unauthorized): ...
class UserDeactivated(Unauthorized): ...
class ChatWriteForbidden(Forbidden): ...
class UserIsBlocked(Forbidden): ...


def _all_subclasses(base: type) -> list[type]:
    found = []
    for sub in base.__subclasses__():
        found += [sub, *_all_subclasses(sub)]
    return found


def _upper_snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).upper()


_BY_NAME = {_upper_snake(c.__name__): c for c in _all_subclasses(RpcError)}
_BY_CODE = {400: BadRequest, 401: Unauthorized, 403: Forbidden, 406: NotAcceptable, 500: ServerError}


async def retry_flood(call: Callable[[], Awaitable[T]], *, attempts: int = 3, max_wait: int = 300) -> T:
    """Await `call()`, retrying when Telegram answers with `FloodWait`::

        msg = await retry_flood(lambda: app.send_message("me", "hi"))

    `call` is a function that returns an awaitable, so each attempt starts a
    fresh request. The wait is `seconds + 1` before every retry. Gives up and
    re-raises after `attempts` tries, or at once if the wait is longer than
    `max_wait` seconds.
    """
    for attempt in range(attempts):
        try:
            return await call()
        except FloodWait as e:
            if attempt == attempts - 1 or e.seconds > max_wait:
                raise
            await asyncio.sleep(e.seconds + 1)
    raise RuntimeError("attempts must be at least 1")
