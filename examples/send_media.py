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

from ferogram import Client

app = Client("me", api_id=12345, api_hash="your_api_hash")


async def main():
    async with app:
        await app.send_photo("me", "photo.jpg", caption="my photo")
        await app.send_document("me", "report.pdf", caption="report")
        await app.send_file("me", "https://example.com/cat.png")
        await app.send_file("me", ["a.jpg", "b.jpg", "clip.mp4"], caption="holiday")
        await app.send_location("me", 48.8584, 2.2945, title="Eiffel Tower", address="Paris")


asyncio.run(main())
