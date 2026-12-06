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

"""Background loops that fetch updates."""

from __future__ import annotations

import asyncio



class UpdateLoopMixin:
    async def _run_updates(self) -> None:
        self._log.debug("update loop started")
        self._update_queue = asyncio.Queue(
            maxsize=self.update_queue_capacity or max(1024, self._workers * 256)
        )
        worker_tasks = [
            asyncio.create_task(self._worker())
            for _ in range(self._workers)
        ]
        try:
            # Seed pts/qts/date/seq. seed_state() re-checks emptiness and
            # writes atomically in one lock acquisition on the Rust side, so
            # a real update landing during the getState RPC below (this box
            # is bound to the live connection) can't race the write and
            # trip MessageBox's is-empty invariant - it just means seeding
            # is skipped because the live update already got there first.
            if await self._message_box.is_empty():
                try:
                    state = await self._rpc({"_": "updates.getState"})
                    seeded = await self._message_box.seed_state(
                        state.get("pts", 0), state.get("qts", 0),
                        state.get("date", 0), state.get("seq", 0),
                    )
                    if seeded:
                        self._log.debug(
                            "seeded state: pts=%s qts=%s date=%s seq=%s",
                            state.get("pts", 0), state.get("qts", 0),
                            state.get("date", 0), state.get("seq", 0),
                        )
                    else:
                        self._log.debug(
                            "getState returned but message_box was already "
                            "seeded by a live update in the meantime; skipped"
                        )
                except Exception as e:
                    self._log.warning("getState failed: %s", e)

            failures = 0
            while True:
                try:
                    if not await self._updates_tick():
                        return
                    failures = 0
                except (asyncio.CancelledError, KeyboardInterrupt):
                    raise
                except Exception as exc:
                    failures += 1
                    self._log.error("update loop iteration failed: %s", exc, exc_info=True)
                    await asyncio.sleep(min(2 ** min(failures, 5), 30))

        except (asyncio.CancelledError, KeyboardInterrupt):
            pass
        finally:
            for _ in worker_tasks:
                await self._update_queue.put(None)
            await asyncio.gather(*worker_tasks)

    async def _updates_tick(self) -> bool:
        conn = self._conn
        if conn is None:
            return False

        # MessageBox is the single authority on timing: it reports
        # 0.0 the instant a diff is actually owed (gap detected, or
        # the no-updates deadline elapsed), and a longer wait otherwise.
        delay = await self._message_box.check_deadline_secs()
        if delay > 0:
            # Cap the sleep so cancellation/shutdown stays responsive
            # even if a channel's deadline is far out.
            await asyncio.sleep(min(delay, 30.0))
            return True

        # Global (pts/qts) difference, if one is due.
        req = await self._message_box.get_difference_bytes()
        if req is not None:
            try:
                body = await conn.rpc_call(req)
                self._diff_failures = 0
            except Exception as e:
                self._log.debug("getDifference error: %s", e)
                await self._message_box.abort_difference()
                self._diff_failures += 1
                await asyncio.sleep(min(2 ** self._diff_failures, 60))
                return True
            try:
                updates_b, users_b, chats_b = await self._message_box.apply_difference(body)
            except Exception as e:
                self._log.warning("apply_difference failed: %s", e)
                await self._message_box.abort_difference()
                return True
            self._log.debug("global diff applied: %d updates", len(updates_b))
            await self._dispatch_raw_batch(updates_b, users_b, chats_b)
            return True

        # Otherwise, a specific channel may need getChannelDifference.
        chan = await self._message_box.next_channel_diff()
        if chan is None:
            # Nothing owed right now; re-check next deadline.
            return True
        channel_id, pts = chan
        access_hash = self._peer_cache.get_channel(channel_id)
        if access_hash is None:
            # Can't build a valid request without the access_hash -
            # give up on this round; it'll be retried once the
            # channel gets resolved through normal use (e.g. the
            # next message the client sends/receives there).
            self._log.debug(
                "channel %s: no access_hash cached, skipping diff at pts=%s "
                "(will retry once the channel is resolved through normal use)",
                channel_id, pts,
            )
            await self._message_box.end_channel_difference(banned=False)
            return True
        try:
            diff = await self._rpc({
                "_": "updates.getChannelDifference",
                "force": False,
                "channel": {
                    "_": "inputChannel",
                    "channel_id": channel_id,
                    "access_hash": access_hash,
                },
                "filter": {"_": "channelMessagesFilterEmpty"},
                "pts": pts,
                "limit": 100,
            }, return_bytes=True)
        except Exception as e:
            msg = str(e)
            banned = "CHANNEL_PRIVATE" in msg or "CHANNEL_INVALID" in msg
            self._log.debug("getChannelDifference error for %s: %s", channel_id, e)
            await self._message_box.end_channel_difference(banned=banned)
            return True
        try:
            updates_b, users_b, chats_b = await self._message_box.apply_channel_difference(diff)
        except Exception as e:
            self._log.warning("apply_channel_difference failed for %s: %s", channel_id, e)
            await self._message_box.end_channel_difference(banned=False)
            return True
        self._log.debug("channel %s diff applied: %d updates", channel_id, len(updates_b))
        await self._dispatch_raw_batch(updates_b, users_b, chats_b)
        return True

    async def _run_frame_pump(self) -> None:
        """Drain `DcConnection.recv_frame()` and feed pushed update frames
        into the MessageBox as they arrive.

        `_run_updates()` only discovers updates when it already knows a gap
        exists (via `check_deadline_secs()`), so it needs something reading
        the socket continuously to notice pushed updates at all. This is
        that reader: it runs alongside `_run_updates()`, not instead of it -
        the deadline/gap poll is still what performs the actual catch-up
        diff, including for channels.

        Reads `self._conn` fresh every iteration instead of capturing it
        once, since `_migrate()` swaps that attribute out. A connection
        already blocked inside `recv_frame()` can't observe that swap until
        the call returns, so `_migrate()` cancels and restarts this task
        against the new connection rather than relying on the fresh read
        alone.
        """
        self._log.debug("frame pump started")
        backoff = 1.0
        while True:
            conn = self._conn
            if conn is None:
                return
            try:
                frame = await conn.recv_frame()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self._log.warning("frame pump: recv failed: %s", exc)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 30.0)
                continue
            if frame is None:
                self._log.warning("frame pump: sender task shut down; pushed updates stopped arriving")
                return
            kind, payload = frame
            if kind == "update":
                backoff = 1.0
                try:
                    result = await self._message_box.process_raw(payload)
                    if result is None:
                        continue
                    updates_b, users_b, chats_b = result
                    self._log.debug("pushed frame applied: %d updates", len(updates_b))
                    await self._dispatch_raw_batch(updates_b, users_b, chats_b)
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    self._log.warning("frame pump: failed to process pushed frame: %s", exc, exc_info=True)
            elif kind == "connected":
                backoff = 1.0
                self._log.debug("frame pump: sender task (re)connected")
                await self._message_box.mark_gap()
            elif kind == "error":
                self._log.warning("frame pump: connection error: %s", payload.decode("utf-8", "replace"))
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 30.0)
