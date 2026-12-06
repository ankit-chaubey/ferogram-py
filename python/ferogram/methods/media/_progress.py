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

import asyncio
from contextlib import suppress
from typing import Any, Awaitable, Callable

from ...transfer import TransferHandle


async def run_with_progress(
    call: Callable[[TransferHandle | None], Awaitable[Any]],
    on_progress: Callable[[int, int], None] | None,
    handle: TransferHandle | None,
) -> Any:
    if on_progress is None:
        return await call(handle)
    handle = handle or TransferHandle()
    stop = asyncio.Event()

    def report() -> None:
        p = handle.progress()
        on_progress(p["done"], p["total"])

    async def ticker() -> None:
        while not stop.is_set():
            await asyncio.sleep(1)
            if not stop.is_set():
                report()

    task = asyncio.ensure_future(ticker())
    try:
        result = await call(handle)
    finally:
        stop.set()
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
    report()
    return result
