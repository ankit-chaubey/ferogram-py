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

"""Upload and download progress, handles and limits."""

from __future__ import annotations

import asyncio
import time


class TransferHandle:
    """Pause / resume / cancel control for upload and download operations.

    Mirrors ferogram's Rust TransferHandle. Create one, pass it as `handle` to
    `upload_file()` or `download_media()`, and call pause() / resume() / cancel()
    from any coroutine or thread.

    Progress is read via .progress() which returns a dict with keys:
        done       - bytes transferred so far
        total      - total bytes (0 if unknown)
        elapsed_ms - milliseconds elapsed since transfer started
        percent    - completion 0.0-100.0
        speed_bps  - bytes per second
        eta_secs   - estimated seconds remaining
        speed_human - e.g. "1.4 MB/s"
        bytes_human - e.g. "12.3 MB / 50.0 MB"

    Example::

        handle = TransferHandle()
        asyncio.get_event_loop().call_later(10, handle.cancel)
        await client.upload_file("big.mp4", on_progress=lambda d, t: print(f"{d}/{t}"), handle=handle)
    """

    def __init__(self) -> None:
        self._paused    = False
        self._cancelled = False
        self._done      = 0
        self._total     = 0
        self._start_ms  = int(time.time() * 1000)

    def pause(self) -> None:
        """Pause after the current chunk finishes."""
        self._paused = True

    def resume(self) -> None:
        """Resume a paused transfer."""
        self._paused = False

    def cancel(self) -> None:
        """Cancel the transfer. The worker raises TransferCancelled after the current chunk."""
        self._cancelled = True

    def is_paused(self) -> bool:
        """Return True while the transfer is paused."""
        return self._paused

    def is_cancelled(self) -> bool:
        """Return True once `cancel()` has been called."""
        return self._cancelled

    def progress(self) -> dict:
        """Return the current progress as a dict.

        The keys are the ones listed in the class description: `done`, `total`,
        `elapsed_ms`, `percent`, `speed_bps`, `eta_secs`, `speed_human` and
        `bytes_human`.
        """
        now_ms   = int(time.time() * 1000)
        elapsed  = max(now_ms - self._start_ms, 1)
        done     = self._done
        total    = self._total
        elapsed_s = elapsed / 1000.0
        speed    = int(done / elapsed_s) if elapsed_s > 0 else 0
        pct      = (done / total * 100.0) if total > 0 else 0.0
        eta      = int((total - done) / speed) if speed > 0 and done < total else 0

        if speed >= 1024 * 1024:
            speed_h = f"{speed / (1024 * 1024):.1f} MB/s"
        elif speed >= 1024:
            speed_h = f"{speed / 1024:.1f} KB/s"
        else:
            speed_h = f"{speed} B/s"

        def _fmt(b: int) -> str:
            if b >= 1024 ** 3:
                return f"{b / 1024**3:.1f} GB"
            if b >= 1024 ** 2:
                return f"{b / 1024**2:.1f} MB"
            if b >= 1024:
                return f"{b / 1024:.1f} KB"
            return f"{b} B"

        return {
            "done":        done,
            "total":       total,
            "elapsed_ms":  elapsed,
            "percent":     min(pct, 100.0),
            "speed_bps":   speed,
            "eta_secs":    eta,
            "speed_human": speed_h,
            "bytes_human": f"{_fmt(done)} / {_fmt(total)}",
        }

    # Internal helpers used by Client methods
    def _set_total(self, total: int) -> None:
        self._total = total

    def _add_bytes(self, n: int) -> None:
        self._done += n

    def _reset_start(self) -> None:
        self._start_ms = int(time.time() * 1000)
        self._done = 0

    async def _poll_pause_cancel(self) -> None:
        """Yield to the event loop while paused; raise if cancelled."""
        while True:
            if self._cancelled:
                raise TransferCancelled("transfer cancelled by caller")
            if not self._paused:
                return
            await asyncio.sleep(0.1)


class TransferCancelled(Exception):
    """Raised when a TransferHandle is cancelled during upload or download."""


# Mirror ferogram's media::MAX_WORKERS_PER_FILE / MAX_PIPELINE_DEPTH.
MAX_WORKERS_PER_FILE = 4


MAX_PIPELINE_DEPTH = 8


class TransferLimits:
    """Concurrency ceilings for file transfers. Mirrors ferogram's Rust
    `TransferLimits` (same highway/trucks model, same field names).

    - `download_tcp_connections` / `upload_tcp_connections` (**Y**): how many
      parallel worker connections a single transfer may open for itself.
      Small files always use 1 regardless of this value; larger files scale
      up towards this ceiling. Default: 4. Max: 4 (same hard ceiling as Rust).
    - `max_tcp_connections`: total worker connections allowed across the
      whole client at once, shared by every upload and download running
      concurrently. Lower this on memory- or socket-constrained devices
      (e.g. Termux on older Android hardware). Default: 12.
    - `download_pipeline_depth` / `upload_pipeline_depth` (**X**): how many
      chunk requests a single connection keeps in flight at once instead of
      waiting for each response before sending the next. Enforced for
      dedicated worker connections (via `DcConnection.into_pipelined_sender()`);
      the shared home-connection fallback path (used when no extra worker
      connections could be opened) still goes one request at a time, since
      that socket can't be handed off to a pipelined sender.
      Default: 1 (pipelining off), same as Rust. Raising it multiplies the
      requests in flight (Y x X), and Telegram answers bursts with
      FLOOD_WAIT, so raise it gradually (2, then 3...). Max: 8.
    - `bypass_tcp_allotments`: skip the size-based lookup tables for **Y**
      entirely and always use `download_tcp_connections` /
      `upload_tcp_connections` directly, regardless of file size. This is an
      override, not just a tuning knob - turning it on means small files
      open as many connections as large ones would. Default: False.

    Example::

        Client(
            ...,
            transfer_limits=TransferLimits(
                download_tcp_connections=1,
                upload_tcp_connections=1,
                max_tcp_connections=12,
                download_pipeline_depth=16,
                upload_pipeline_depth=16,
                bypass_tcp_allotments=False,
            ),
        )
    """

    __slots__ = (
        "download_tcp_connections",
        "upload_tcp_connections",
        "max_tcp_connections",
        "download_pipeline_depth",
        "upload_pipeline_depth",
        "bypass_tcp_allotments",
    )

    def __init__(
        self,
        download_tcp_connections: int = 4,
        upload_tcp_connections: int = 4,
        max_tcp_connections: int = 12,
        download_pipeline_depth: int = 1,
        upload_pipeline_depth: int = 1,
        bypass_tcp_allotments: bool = False,
    ) -> None:
        # Same clamps as Rust's TransferLimits::normalized(): Y in 1..=4
        # (more connections per file makes Telegram shed them), X in 1..=8.
        self.download_tcp_connections = min(max(1, download_tcp_connections), MAX_WORKERS_PER_FILE)
        self.upload_tcp_connections   = min(max(1, upload_tcp_connections), MAX_WORKERS_PER_FILE)
        self.max_tcp_connections      = max(1, max_tcp_connections)
        self.download_pipeline_depth  = min(max(1, download_pipeline_depth), MAX_PIPELINE_DEPTH)
        self.upload_pipeline_depth    = min(max(1, upload_pipeline_depth), MAX_PIPELINE_DEPTH)
        self.bypass_tcp_allotments    = bypass_tcp_allotments

    def __repr__(self) -> str:
        return (
            "TransferLimits("
            f"download_tcp_connections={self.download_tcp_connections}, "
            f"upload_tcp_connections={self.upload_tcp_connections}, "
            f"max_tcp_connections={self.max_tcp_connections}, "
            f"download_pipeline_depth={self.download_pipeline_depth}, "
            f"upload_pipeline_depth={self.upload_pipeline_depth}, "
            f"bypass_tcp_allotments={self.bypass_tcp_allotments})"
        )


_AUDIO_MIME   = "audio/mpeg"


_VIDEO_MIME   = "video/mp4"


_VOICE_MIME   = "audio/ogg"


_STICKER_MIME = "image/webp"
