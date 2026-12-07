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

# Download received media with a progress callback and a cancellable handle.

from ferogram import Client, TransferCancelled, TransferHandle, filters

app = Client("bot", bot_token="123:TOKEN")


@app.on_message(filters.incoming, filters.media)
async def save(client, message):
    handle = TransferHandle()
    try:
        path = await message.download(
            "downloads/file",
            on_progress=lambda done, total: print(f"{done}/{total} bytes"),
            handle=handle,
        )
    except TransferCancelled:
        return await message.reply("Cancelled")
    await message.reply(f"Saved to {path}")


app.run()
