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

"""Start, stop and run."""

from __future__ import annotations

import asyncio
import time
from contextlib import suppress
from typing import TYPE_CHECKING, Any

from .._ferogram import DcConnection
from .._ferogram import FileSession, StringSession
from .._internal import (
    _session_tag,
)


if TYPE_CHECKING:
    from .main import Client


class LifecycleMixin:
    """Start, stop and run."""
    async def start(
        self,
        *,
        phone: str | None = None,
        bot_token: str | None = None,
        password: str | None = None,
        session_string: str | None = None,
    ) -> "Client":
        """Connect to Telegram, sign in if needed, and return the client.

        Does nothing if the client is already connected. On a new session a bot is
        signed in with `bot_token`, and a user account goes through the interactive
        login (phone, code, and the 2FA password if one is set). An existing
        session is reused without asking anything.

        `phone`, `bot_token`, `password` and `session_string` override the values
        given to the constructor for this call.
        """
        if self._conn is not None:
            return self

        # Per-call overrides take precedence over constructor-time values.
        if phone is not None:
            self._phone = phone
        if bot_token is not None:
            self.bot_token = bot_token
        if password is not None:
            self._password = password
        if session_string is not None:
            self.session_string = session_string

        api_id, api_hash = self._require_creds()

        session = self.session
        if self.session_string:
            session = StringSession(self.session_string)
        elif isinstance(session, str):
            path = session if session.endswith(".session") else session + ".session"
            session = FileSession(path)

        # session_string may have been overridden by this call (vs the
        # constructor), so recompute the tag before it appears in any log
        # line below.
        self._log.extra["client"] = _session_tag(self.session, self.session_string)

        self._log.info("connecting (session=%r)", repr(session))
        t0 = time.monotonic()
        self._conn = await DcConnection.connect(
            session, api_id, api_hash, self._dc_id_override,
            test_mode=self.test_mode, transport=self.transport,
            proxy_secret=self.proxy_secret, domain=self.domain,
            dc_addr=self.dc_addr, proxy=self.proxy, pfs=self.pfs,
            flood_sleep_threshold=self._flood_sleep_threshold,
            stream_updates=True,
        )
        connect_ms = int((time.monotonic() - t0) * 1000)
        self._dc_id = self._conn.dc_id
        self._log.extra["client"] = f"{_session_tag(self.session, self.session_string)} dc{self._dc_id}"
        self._log.info("connected to DC%d in %dms", self._dc_id, connect_ms)
        await self._load_persisted_update_state()
        self._conn.bind_message_box(self._message_box)
        await self._load_persisted_peer_cache()
        self._peer_cache_save_task = asyncio.create_task(self._peer_cache_autosave_loop())
        if self._future_auth_token is not None:
            # Don't clobber a real token the session already persisted
            # from a previous sign_out() with a stale constructor value.
            existing = await self._conn.get_future_auth_token()
            if existing is None:
                await self._conn.set_future_auth_token(self._future_auth_token)
        await self._init_connection()
        if not await self.is_authorized():
            if self.bot_token:
                await self.bot_sign_in(self.bot_token)
                self._log.info("signed in as bot")
            else:
                await self._interactive_login()
            await self._conn.set_home_dc(self._conn.dc_id)
            await self._conn.save_session()
        else:
            self._log.info("reusing existing session")
        await self.get_me()
        return self

    async def stop(self) -> None:
        """Disconnect and persist final state. Does NOT log the account out
        of Telegram - the auth key and session stay valid for next start().
        Call `sign_out()` yourself first if you actually want to deauthorize."""
        if self._conn:
            if self._peer_cache_save_task is not None:
                self._peer_cache_save_task.cancel()
                with suppress(asyncio.CancelledError):
                    await self._peer_cache_save_task
                self._peer_cache_save_task = None
            with suppress(Exception):
                # Final unconditional flush so nothing learned since the
                # last autosave tick is lost - mirrors the Rust core's
                # save-on-shutdown in its own snapshot saver task.
                await self._flush_peer_cache()
            with suppress(Exception):
                await self._flush_update_state()
            with suppress(Exception):
                await self._conn.save_session()
            self._conn = None
            self._log.info("disconnected")

    async def run_until_disconnected(self) -> None:
        """Start the client if needed and process updates until interrupted.

        Handlers run while this is awaited. Use it from async code, usually after
        `await app.start()`. It returns on Ctrl+C or when the task is cancelled. It
        does not disconnect; call `stop()` or use `async with app` for that.
        """
        await self.start()
        self._frame_pump_task = asyncio.create_task(self._run_frame_pump())
        try:
            await self._run_updates()
        except (KeyboardInterrupt, asyncio.CancelledError):
            pass
        finally:
            if self._frame_pump_task is not None:
                self._frame_pump_task.cancel()
                with suppress(asyncio.CancelledError):
                    await self._frame_pump_task
            if self._peer_cache_save_task is not None:
                self._peer_cache_save_task.cancel()
                with suppress(asyncio.CancelledError):
                    await self._peer_cache_save_task
                self._peer_cache_save_task = None
            with suppress(Exception):
                await self._flush_peer_cache()
            with suppress(Exception):
                await self._flush_update_state()

    def run(self) -> None:
        """Run the client until Ctrl+C. Blocking, for simple scripts and bots::

            app.run()

        This wraps `run_until_disconnected()` in `asyncio.run`. Inside an existing
        event loop use `await app.start()` and `await app.run_until_disconnected()`.
        """
        try:
            asyncio.run(self.run_until_disconnected())
        except KeyboardInterrupt:
            pass

    async def __aenter__(self) -> "Client":
        return await self.start()

    async def __aexit__(self, *_: Any) -> None:
        await self.stop()

    async def signal_network_restored(self) -> None:
        """Reconnect after a network outage.

        Drops the current connection (if any) and re-establishes it.
        The Rust layer has no explicit reconnect signal; dropping and
        reconnecting is equivalent and safe since sessions are persisted.
        Does nothing if the client was never started.
        """
        if self._conn is None:
            return
        self._conn = None
        await self.start()
