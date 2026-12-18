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

"""RPC calls, DC migration and worker connections."""

from __future__ import annotations

import asyncio
import time
from contextlib import asynccontextmanager, suppress

from .._ferogram import DcConnection, FileSession, StringSession
from .._internal import _parse_migrate, _session_tag
from .._wire import (
    _build_help_get_config,
    _build_import_authorization,
    _build_init_connection,
    _build_invoke_with_layer,
)
from ..errors import RpcError
from ..raw import tl as _tl
from ..raw.generated._tl_schema import _SCHEMA, _SCHEMA_BY_CID, LAYER


class ConnectionMixin:
    async def _rpc(
        self, obj: dict, _retried_restart: bool = False, return_bytes: bool = False,
        _migrations: int = 0,
    ) -> dict | bytes:
        conn = self._require_conn()
        if isinstance(obj, (bytes, bytearray)):
            method, req_bytes = "raw", bytes(obj)
        else:
            method = obj.get("_", "?")
            req_bytes = _tl.serialize_object(obj, _SCHEMA) if type(obj) is dict else _tl.serialize(obj, _SCHEMA)
        t0 = time.monotonic()
        try:
            resp_bytes = await conn.rpc_call(req_bytes)
        except RuntimeError as e:
            elapsed_ms = int((time.monotonic() - t0) * 1000)
            msg = str(e)
            dc = _parse_migrate(msg)
            if dc is not None:
                self._log.debug("rpc %s failed after %dms: %s", method, elapsed_ms, msg)
                if _migrations >= 3:
                    raise RpcError.from_runtime(e) from e
                async with self._migrate_lock:
                    if self._conn is conn:
                        await self._migrate(dc, reason=f"{method} -> {msg}")
                return await self._rpc(obj, return_bytes=return_bytes, _migrations=_migrations + 1)
            if "SESSION_PASSWORD_NEEDED" in msg:
                if return_bytes:
                    raise
                return {"_": "rpc_error", "error_code": 401,
                        "error_message": "SESSION_PASSWORD_NEEDED"}
            if "AUTH_RESTART" in msg and not _retried_restart:
                # AUTH_RESTART is transient right after a fresh auth key is
                # created on a new DC (e.g. after migrating for auth.sendCode).
                # Telegram expects the same request to simply be resent.
                self._log.debug("AUTH_RESTART received for %s, retrying request once", method)
                return await self._rpc(obj, _retried_restart=True, return_bytes=return_bytes)
            self._log.debug("rpc %s failed after %dms: %s", method, elapsed_ms, msg)
            typed = RpcError.from_runtime(e)
            if typed is e:
                raise
            raise typed from e
        if self._log.isEnabledFor(10):
            self._log.debug("rpc %s (%dms)", method, int((time.monotonic() - t0) * 1000))
        if return_bytes:
            # Caller needs the exact wire bytes (e.g. to feed straight into
            # `MessageBox.apply_difference`/`apply_channel_difference`), not
            # the dict form. Cache population still runs off a best-effort
            # dict decode so peer resolution keeps working either way.
            try:
                self._populate_cache(_tl.deserialize(resp_bytes, _SCHEMA_BY_CID))
            except Exception:
                pass
            return resp_bytes
        result = _tl.deserialize(resp_bytes, _SCHEMA_BY_CID)
        self._populate_cache(result)
        return result

    async def _migrate(self, dc_id: int, reason: str = "") -> None:
        api_id, api_hash = self._require_creds()
        if reason:
            self._log.info("migrating to DC%d (%s)", dc_id, reason)
        else:
            self._log.info("migrating to DC%d", dc_id)
        session = self.session
        if isinstance(session, str):
            path = session if session.endswith(".session") else session + ".session"
            session = FileSession(path)
        t0 = time.monotonic()
        self._conn = await DcConnection.connect(
            session, api_id, api_hash, dc_id,
            test_mode=self.test_mode, transport=self.transport,
            proxy_secret=self.proxy_secret, domain=self.domain,
            proxy=self.proxy, pfs=self.pfs,
            flood_sleep_threshold=self._flood_sleep_threshold,
            stream_updates=True,
        )
        self._dc_id = dc_id
        self._log.extra["client"] = f"{_session_tag(self.session, self.session_string)} dc{self._dc_id}"
        # Same MessageBox, new connection - rebind so pts/qts/gap state
        # carries over the migration instead of resetting.
        self._conn.bind_message_box(self._message_box)
        # The pump task (if `run_until_disconnected()` started one) is
        # sitting in an `await conn.recv_frame()` on the *old* connection
        # object, which just got replaced above - it can't see the swap
        # until that await returns (which, for a healthy old connection,
        # may be a long time / never). Restart it against the new one
        # rather than leave pushed updates undrained after a migration.
        if self._frame_pump_task is not None:
            self._frame_pump_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._frame_pump_task
            self._frame_pump_task = asyncio.create_task(self._run_frame_pump())
        await self._init_connection()
        connect_ms = int((time.monotonic() - t0) * 1000)
        self._log.info("migrated to DC%d in %dms", dc_id, connect_ms)

    async def _init_connection_on(self, conn: "DcConnection", inner: bytes | None = None) -> dict:
        """Send invokeWithLayer(initConnection(...)) on an arbitrary connection.

        `inner` defaults to help.getConfig (the normal registration query).
        Pass a different pre-serialized inner query (e.g.
        auth.importAuthorization) to combine connection registration with
        authorization binding in a single round trip -- the same thing
        ferogram's Rust core does in `Client::open_worker_conn`.
        """
        api_id, _ = self._require_creds()
        if inner is None:
            inner = _build_help_get_config()
        init = _build_init_connection(
            api_id, self.device, self.system_version, self.app_version,
            self.system_lang_code, self.lang_pack, self.lang_code, inner,
        )
        wrapped = _build_invoke_with_layer(LAYER, init)
        resp_bytes = await conn.rpc_call(wrapped)
        return _tl.deserialize(resp_bytes, _SCHEMA_BY_CID)

    async def _init_connection(self) -> None:
        config = await self._init_connection_on(self._require_conn())
        await self._apply_dc_options(config.get("dc_options") or [])

    async def _apply_dc_options(self, dc_options: "list[dict]") -> None:
        """Persist the address help.getConfig reports for our current DC,
        honoring `allow_ipv6`. Only touches the DC we're connected to right
        now - not a full multi-DC table refresh, and it never forces a
        reconnect; it just makes the *next* connect pick the right family.
        """
        if not dc_options or self._conn is None:
            return
        best = None
        for opt in dc_options:
            if opt.get("id") != self._dc_id:
                continue
            if opt.get("media_only") or opt.get("cdn") or opt.get("tcpo_only"):
                continue
            if bool(opt.get("ipv6")) == self.allow_ipv6:
                best = opt
                break
            if best is None:
                best = opt  # fallback: still connectable, just not the preferred family
        if best is None:
            return
        addr = f"{best['ip_address']}:{best['port']}"
        try:
            await self._conn.set_dc_addr(self._dc_id, addr)
        except Exception as exc:
            self._log.debug("failed to persist DC address from getConfig: %s", exc)

    def _session_backend(self):
        """Resolve self.session into a concrete session backend object."""
        session = self.session
        if self.session_string:
            return StringSession(self.session_string)
        if isinstance(session, str):
            path = session if session.endswith(".session") else session + ".session"
            return FileSession(path)
        return session

    async def _open_worker_conn(self, dc_id: int | None = None) -> "DcConnection":
        """Open an independent, fully-authorized DcConnection to `dc_id`.

        This is what makes parallel transfers actually parallel: each
        worker gets its own socket and its own `rpc_call`, so concurrent
        calls never contend on the lock inside a single shared
        DcConnection. Mirrors ferogram's Rust `Client::open_worker_conn`.

        - Same DC as the home connection: reuses the cached home auth key.
          No DH, no authorization step.
        - A different DC: reuses a cached key for that DC if the session
          already has one, otherwise performs a fresh DH. Either way the
          resulting connection is bound to the account via
          auth.exportAuthorization / auth.importAuthorization unless this
          DC was already bound earlier in this run (export tokens are
          single-use, so that binding only ever happens once per DC per
          process).
        """
        api_id, api_hash = self._require_creds()
        target_dc = dc_id or self._dc_id
        session = self._session_backend()

        # DcConnection.connect() persists to the session backend on every
        # call. Serialize opens so concurrent worker startups can't
        # load+save the session file at the same time and clobber each
        # other's entries; this only costs one handshake's worth of
        # latency at transfer setup, not per-chunk.
        async with self._worker_conn_lock:
            conn = await DcConnection.connect(
                session, api_id, api_hash, target_dc,
                test_mode=self.test_mode, transport=self.transport,
                proxy_secret=self.proxy_secret, domain=self.domain,
                proxy=self.proxy, pfs=self.pfs,
                flood_sleep_threshold=self._flood_sleep_threshold,
            )

            if target_dc == self._dc_id or target_dc in self._auth_imported_dcs:
                await self._init_connection_on(conn)
                return conn

            export = await self._rpc({"_": "auth.exportAuthorization", "dc_id": target_dc})
            inner = _build_import_authorization(export["id"], export["bytes"])
            await self._init_connection_on(conn, inner=inner)
            self._auth_imported_dcs.add(target_dc)
            return conn

    @asynccontextmanager
    async def _worker_slot(self, dc_id: int | None = None):
        """Open a worker connection, holding one `max_tcp_connections`
        permit for as long as it's in use.

        Use this instead of calling `_open_worker_conn` directly whenever
        the connection is part of a parallel transfer's worker pool - it's
        what actually enforces the global cap across every upload/download
        running at once, not just within a single transfer.
        """
        async with self._transfer_semaphore:
            conn = await self._open_worker_conn(dc_id)
            yield conn
