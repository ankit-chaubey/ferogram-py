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

# Call any API method through the raw proxy. Peers are resolved for you
# and the result is the raw TL data as a dict.

import asyncio

from ferogram import Client

app = Client("me", api_id=12345, api_hash="your_api_hash")


async def main():
    async with app:
        result = await app.raw.messages.GetHistory(peer="@durov", limit=5)
        for msg in result.get("messages", []):
            print(msg.get("id"), msg.get("message", "")[:80])


asyncio.run(main())
