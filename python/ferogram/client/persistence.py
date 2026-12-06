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

"""Saving and loading update state and the peer cache."""

from __future__ import annotations

import asyncio

from .._ferogram import MessageBox


class PersistenceMixin:
    async def _load_persisted_update_state(self) -> None:
        """If `catch_up=True`, restore `MessageBox` from whatever
        pts/qts/date/seq state was persisted last run, so `getDifference`
        resumes from the pre-shutdown position instead of jumping straight
        to the current server state and silently skipping whatever came in
        while disconnected. No-op when `catch_up` is off, or when nothing
        has been saved yet (first run, fresh session) - the existing
        `MessageBox()` in `__init__` is left as-is and gets seeded from a
        fresh `updates.getState` at the start of `_run_updates()`, same as
        before."""
        if not self.catch_up:
            return
        conn = self._require_conn()
        pts, qts, date, seq, channels = await conn.get_persisted_update_state()
        if pts <= 0:
            self._log.debug(
                "catch_up requested but no saved update state; starting fresh"
            )
            return
        self._message_box = MessageBox.load(pts, qts, date, seq, channels)
        self._log.debug(
            "update state restored: pts=%d, qts=%d, seq=%d, %d channels tracked",
            pts, qts, seq, len(channels),
        )

    async def _flush_update_state(self) -> None:
        """Push the current pts/qts/date/seq snapshot into the Rust
        binding's in-memory session record and persist it, so a future
        `catch_up=True` run has something real to load. Cheap enough to
        call unconditionally on every autosave tick and on shutdown -
        unlike the peer cache there's no dirty flag, since pts advances on
        essentially every update."""
        conn = self._conn
        if conn is None:
            return
        pts, qts, date, seq, channels = await self._message_box.session_state()
        if pts <= 0:
            return
        await conn.sync_persisted_update_state(pts, qts, date, seq, channels)
        await conn.save_session()

    async def _load_persisted_peer_cache(self) -> None:
        """Seed `self._peer_cache` from whatever the session file already
        has, right after connect() and before the first RPC. Without this,
        every peer has to be re-resolved from scratch each run even though
        the Rust binding already persisted them - see
        `DcConnection.get_persisted_peers()`."""
        conn = self._require_conn()
        peers, min_peers = await conn.get_persisted_peers()
        self._peer_cache.load_persisted(peers, min_peers)
        cache = self._peer_cache
        self._log.debug(
            "peer cache restored: %d users, %d channels, %d communities, "
            "%d chats, %d channels_min, %d min-peer contexts",
            len(cache._users),
            len(cache._channels),
            len(cache._communities),
            len(cache._chats),
            len(cache.channels_min),
            len(cache.min_contexts),
        )

    async def _flush_peer_cache(self) -> None:
        """Push the current peer cache into the Rust binding's in-memory
        snapshot and persist it. Safe to call even when nothing changed -
        callers should check `self._peer_cache.dirty` first to avoid
        needless disk writes on the autosave interval."""
        conn = self._conn
        if conn is None:
            return
        peers, min_peers = self._peer_cache.to_persisted()
        await conn.sync_persisted_peers(peers, min_peers)
        await conn.save_session()
        self._peer_cache.dirty = False

    async def _peer_cache_autosave_loop(self) -> None:
        try:
            while True:
                await asyncio.sleep(self._peer_cache_save_interval)
                if self._peer_cache.dirty:
                    try:
                        await self._flush_peer_cache()
                    except Exception as exc:
                        self._log.warning("peer cache autosave failed: %s", exc)
                try:
                    await self._flush_update_state()
                except Exception as exc:
                    self._log.warning("update state autosave failed: %s", exc)
        except asyncio.CancelledError:
            pass
