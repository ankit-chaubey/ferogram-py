# Copyright (c) Ankit Chaubey <ankitchaubey.dev@gmail.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
#
# ferogram is a high-performance Telegram MTProto framework written in Rust.
# ferogram-py is a Python MTProto library powered by ferogram, delivering
# native Rust performance through a clean and Pythonic API for building
# Telegram clients, bots, and applications.
#
# Rust: https://github.com/ankit-chaubey/ferogram
# Python: https://github.com/ankit-chaubey/ferogram-py
#
# If you use or modify this code, keep this notice at the top of the file
# and include the LICENSE-MIT or LICENSE-APACHE file from this repository.

"""The Client class."""

from __future__ import annotations

import asyncio
import os
import warnings
from typing import Any

from .._ferogram import (
    CustomSession,
    DcConnection,
    FileSession,
    MemorySession,
    MessageBox,
    SqliteSession,
    StringSession,
)
from .._internal import (
    _ALL_EVENTS,
    _ClientLoggerAdapter,
    _log,
    _parse_proxy_link,
    _session_tag,
)
from .._wire import (
    _APP_VERSION,
    _DEVICE_MODEL,
    _LANG_CODE,
    _LANG_PACK,
    _SYSTEM_LANG,
    _SYSTEM_VERSION,
    _Handler,
)
from ..errors import RpcError
from ..methods import (
    AuthMethods,
    BotMethods,
    ChatMethods,
    DialogMethods,
    InviteMethods,
    MediaMethods,
    MessageMethods,
    ParticipantMethods,
    UserMethods,
)
from ..raw import tl as _tl
from ..raw.generated._tl_schema import _SCHEMA
from ..raw.peer_cache import PeerCache
from ..raw.proxy import RawProxy
from ..rich import _RichMixin
from ..transfer import TransferLimits
from ..types import ParseMode
from .connection import ConnectionMixin
from .dispatch import DispatchMixin
from .entities import EntityMixin
from .handlers import HandlerMixin
from .lifecycle import LifecycleMixin
from .persistence import PersistenceMixin
from .update_loops import UpdateLoopMixin


class Client(HandlerMixin, DispatchMixin, UpdateLoopMixin, ConnectionMixin, EntityMixin, PersistenceMixin, LifecycleMixin, AuthMethods, UserMethods, MessageMethods, DialogMethods, ChatMethods, ParticipantMethods, InviteMethods, MediaMethods, BotMethods, _RichMixin):
    """Telegram client for user accounts and bots.

    Create one with a session name and API credentials, register handlers with
    the `on_*` decorators, then call `run()`::

        from ferogram import Client, filters

        app = Client("mybot", api_id=123456, api_hash="abc...", bot_token="123:TOKEN")

        @app.on_message(filters.command("start"))
        async def start(client, message):
            await message.reply("Hello!")

        app.run()

    Without `bot_token` the client signs in as a user and asks for the phone
    number and login code in the terminal on first start. The session is saved,
    so later runs reconnect without asking again.

    Wherever a method takes a `peer`, pass a username (`"@name"` or a t.me
    link), `"me"`, an integer ID, or a `User` or `Chat`. IDs follow the Bot API
    convention: positive for users, negative for basic groups, and `-100...` for
    channels and supergroups. `ValueError` is raised if the peer can't be
    resolved.

    Account and session:

    `session` is a name or a session object. A name is stored as
    `<name>.session` in the working directory. `session_string` loads a
    `StringSession` instead and takes priority over `session`. `api_id`,
    `api_hash` and `bot_token` fall back to the `API_ID`, `API_HASH` and
    `BOT_TOKEN` environment variables. `phone` skips the phone prompt on user
    login and `password` answers the 2FA prompt. `future_auth_token` seeds a
    token for fast re-login on stateless setups; it is ignored if the session
    already holds one.

    Network:

    `proxy` is a SOCKS5 proxy. For an MTProxy pass `proxy_link` (a
    `tg://proxy?...` link); it sets `dc_addr`, `transport`, `proxy_secret` and
    `domain` for you and overrides any values passed for them. `transport` is
    one of `"full"` (default), `"abridged"`, `"intermediate"`, `"http"`,
    `"obfuscated"`, `"padded_intermediate"`, `"faketls"` or `"fastest"`.
    `domain` is the SNI hostname and is only used with `"faketls"`.
    `proxy_secret` only applies to the obfuscated transports. `dc_addr`
    connects to an explicit address. `dc_id` picks the DC for the first connect
    (0 means automatic), `test_mode` uses Telegram's test servers,
    `allow_ipv6` permits IPv6, and `pfs` enables perfect forward secrecy.
    `resilient_connect` is deprecated and has no effect.

    Updates:

    `catch_up=True` restores the saved update state at start, so updates that
    arrived while the client was offline are fetched. `workers` is the number
    of concurrent dispatch workers (default 4). `update_queue_capacity` caps
    the pending update queue (default `max(1024, workers * 256)`) and
    `update_overflow` decides what happens when it is full: `"drop_oldest"`
    (default), `"drop_newest"`, or `None` to wait and never drop.

    Sending and errors:

    `parse_mode` (`"markdown"`, `"html"` or `None`) is the default for outgoing
    text; each method can override it. `flood_sleep_threshold` is the longest
    `FloodWait`, in seconds, that is waited out automatically. Longer waits
    raise `FloodWait`. `transfer_limits` is a `TransferLimits` that bounds
    upload and download connections.

    Client info:

    `device`, `system_version`, `app_version`, `lang_code`,
    `system_lang_code` and `lang_pack` are the client details reported to
    Telegram on connect.
    """
    def __init__(
        self,
        session: "str | FileSession | MemorySession | StringSession | SqliteSession | CustomSession" = "ferogram",
        *,
        api_id: int | None = None,
        api_hash: str | None = None,
        bot_token: str | None = None,
        phone: str | None = None,
        password: str | None = None,
        proxy: str | None = None,
        proxy_secret: str | None = None,
        proxy_link: str | None = None,
        domain: str | None = None,
        transport: str | None = None,
        test_mode: bool = False,
        dc_id: int = 0,
        allow_ipv6: bool = False,
        dc_addr: str | None = None,
        resilient_connect: bool = False,
        catch_up: bool = False,
        pfs: bool = False,
        future_auth_token: bytes | None = None,
        device: str | None = None,
        system_version: str | None = None,
        app_version: str | None = None,
        lang_code: str | None = None,
        system_lang_code: str | None = None,
        lang_pack: str | None = None,
        session_string: str | None = None,
        update_queue_capacity: int | None = None,
        update_overflow: str | None = "drop_oldest",
        parse_mode: ParseMode | str | None = None,
        workers: int = 4,
        flood_sleep_threshold: int = 60,
        transfer_limits: "TransferLimits | None" = None,
    ) -> None:
        self.session                  = session
        self._log                     = _ClientLoggerAdapter(_log, {"client": _session_tag(session, session_string)})
        self.api_id                   = api_id or int(os.environ.get("API_ID", 0)) or None
        self.api_hash                 = api_hash or os.environ.get("API_HASH")
        self.bot_token                = bot_token or os.environ.get("BOT_TOKEN")
        self._phone                   = phone
        self._password                = password
        self.proxy                    = proxy
        # `proxy_secret` only configures the AES-obfuscation secret used
        # together with `transport="obfuscated"`/`"padded_intermediate"`.
        # It does not address a proxy on its own - `proxy` above is a SOCKS5
        # relay, unrelated to MTProxy. Pass a full `tg://proxy?...` link via
        # `proxy_link` instead for the common case; it derives dc_addr,
        # transport, and proxy_secret from the link for you.
        self.proxy_secret             = proxy_secret
        # "full" (default), "abridged", "intermediate", "http",
        # "obfuscated", "padded_intermediate", or "fastest" (races a couple
        # of built-in transports on a fresh handshake only; a resumed
        # connection with a saved key ignores this and reuses whatever
        # transport it was established on).
        self.transport                = transport
        # SNI hostname presented in the fake TLS ClientHello. Only used (and
        # required) when `transport="faketls"`; ignored for every other
        # transport.
        self.domain                   = domain
        self.test_mode                = test_mode
        # 0 = auto (session's persisted home DC, else DC2). Only applied on
        # the initial connect in start() - _migrate() and worker
        # connections always target an explicit DC of their own.
        self._dc_id_override          = dc_id
        self.allow_ipv6               = allow_ipv6
        self.dc_addr                  = dc_addr
        if proxy_link:
            # An MTProxy link dictates its own address and transport, same
            # as ferogram's Rust `ClientBuilder.proxy_link()` - it wins over
            # any `dc_addr`/`transport`/`proxy_secret`/`domain` passed
            # alongside it. Connecting to the proxy's host:port with the
            # transport it requires is functionally identical to the Rust
            # core's dedicated MTProxy path: both just apply the same
            # obfuscated/padded-intermediate/faketls framing to whatever
            # address gets dialed.
            derived = _parse_proxy_link(proxy_link)
            self.dc_addr      = derived["dc_addr"]
            self.transport    = derived["transport"]
            self.proxy_secret = derived["proxy_secret"]
            self.domain       = derived["domain"]
        if resilient_connect:
            warnings.warn(
                "resilient_connect has no effect and will be removed",
                DeprecationWarning, stacklevel=2,
            )
        self.resilient_connect        = resilient_connect
        self.catch_up                 = catch_up
        self.pfs                      = pfs
        # Seeds a future_auth_token for fast re-login on the very first
        # connect, for stateless setups that store the token themselves
        # instead of relying on the session file. Only applied if the
        # session doesn't already have one persisted - see start().
        self._future_auth_token       = future_auth_token
        self.device                   = device or _DEVICE_MODEL
        self.system_version           = system_version or _SYSTEM_VERSION
        self.app_version              = app_version or _APP_VERSION
        self.lang_code                = lang_code or _LANG_CODE
        self.system_lang_code         = system_lang_code or _SYSTEM_LANG
        self.lang_pack                = lang_pack or _LANG_PACK
        self.session_string           = session_string
        self.update_queue_capacity    = update_queue_capacity
        self.update_overflow          = update_overflow
        self.parse_mode               = parse_mode
        self._workers                 = workers
        self._flood_sleep_threshold   = flood_sleep_threshold
        self._transfer_limits         = transfer_limits or TransferLimits()
        # Bounds total worker connections open at once across every
        # concurrent upload/download this client is running - mirrors the
        # Rust core's `max_tcp_connections` (the "city-wide speed limit").
        self._transfer_semaphore      = asyncio.Semaphore(self._transfer_limits.max_tcp_connections)
        self._conn: DcConnection | None = None
        self._migrate_lock = asyncio.Lock()
        self._seen_entities: set[bytes] = set()
        self._event_by_cid: dict[int, str] = {}
        self._me_username: str | None = None
        self._dropped_updates = 0
        self._diff_failures = 0
        self._frame_pump_task: asyncio.Task | None = None
        # Periodic flush of the peer access-hash cache to the session file.
        # Mirrors the Rust core's dirty-flag + 60s interval snapshot saver:
        # the cache changes far more often than it's worth hitting disk for,
        # so writes are batched instead of happening on every new peer.
        self._peer_cache_save_task: asyncio.Task | None = None
        self._peer_cache_save_interval = 60
        self._dc_id: int = 0
        # DCs we've already bound a worker connection's auth key to via
        # auth.importAuthorization this process run (export tokens are
        # single-use, so this is only ever done once per foreign DC).
        self._auth_imported_dcs: set[int] = set()
        # DcConnection.connect() loads + saves the session file on every
        # call. Worker connections for parallel transfers are opened one at
        # a time under this lock so two opens can't race that load/save
        # cycle and clobber each other's auth key entries.
        self._worker_conn_lock = asyncio.Lock()
        self._handlers: dict[str, dict[int, list[_Handler]]] = {
            e: {} for e in _ALL_EVENTS
        }
        # _dispatch() runs on every incoming update and needs handler groups
        # in ascending order; handlers are registered once at startup but
        # dispatched at update-rate, so cache the sort instead of redoing
        # it per update. Invalidated in _add_handler().
        self._handler_groups_sorted: dict[str, list[int]] = {}
        self._update_queue: asyncio.Queue | None = None
        self._peer_cache = PeerCache()
        self._entities: dict[tuple[str, int], dict] = {}
        # Owns pts/qts/date/seq + per-channel pts and does the actual gap
        # detection/buffering (see ferogram-msgbox). Lives here, not on
        # DcConnection, so it survives a DC migration - `start()`/`_migrate()`
        # rebind it to whichever connection is current via
        # `conn.bind_message_box(self._message_box)`.
        self._message_box = MessageBox()
        self.raw = RawProxy(self)

    def _resolve_pm(self, local: ParseMode | str | None) -> ParseMode | None:
        mode = local if local is not None else self.parse_mode
        return None if mode in (None, "", "none") else ParseMode(mode)

    def _parse_text(self, text: str, parse_mode: ParseMode | str | None) -> tuple[str, list]:
        mode = self._resolve_pm(parse_mode)
        if mode is ParseMode.MARKDOWN:
            return _tl.parse_markdown(text)
        if mode is ParseMode.HTML:
            return _tl.parse_html(text)
        return text, []

    def _require_creds(self) -> tuple[int, str]:
        if not self.api_id or not self.api_hash:
            raise ValueError("api_id and api_hash required.")
        return self.api_id, self.api_hash

    @property
    def _client(self) -> "Client":
        # self._client kept for compat; returns self
        return self

    def _require_conn(self) -> DcConnection:
        if self._conn is None:
            raise RuntimeError("Call await app.start() first.")
        return self._conn

    async def invoke(self, func: Any) -> dict:
        """Send a raw TL request and return the result as a dict.

        `func` is a request object from `ferogram.raw` or a dict such as
        `{"_": "help.getConfig"}`. Peers are not resolved here, so peer fields must
        already be `Input*` objects or dicts. To pass usernames and IDs instead, call
        `app.raw.<namespace>.<Method>(...)`, which resolves peers and fills in simple
        defaults. `await app(func)` does the same as `await app.invoke(func)`.

        Every field that isn't optional is required, in both the typed and the dict
        form. Fields Telegram did not set are missing from the result, so read them
        with `.get()`. Telegram errors raise the matching `RpcError` subclass, and data
        center migrations and `AUTH_RESTART` are handled like in the high-level methods.
        """
        if hasattr(func, "to_bytes"):
            tl_bytes = func.to_bytes()
        elif isinstance(func, dict):
            tl_bytes = _tl.serialize(func, _SCHEMA)
        else:
            tl_bytes = _tl.serialize_object(func.to_dict(), _SCHEMA)
        result = await self._rpc(tl_bytes)
        if isinstance(result, dict) and result.get("_") == "rpc_error":
            msg = f"rpc error {result.get('error_code')}: {result.get('error_message')}"
            raise RpcError.from_runtime(RuntimeError(msg))
        return result

    async def __call__(self, func: Any) -> dict:
        """Same as `invoke()`: `await app(request)`."""
        return await self.invoke(func)

    def __repr__(self) -> str:
        state = "connected" if self._conn else "disconnected"
        return f"Client(session={self.session!r}, {state})"
