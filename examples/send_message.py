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

# Send, edit and delete messages, formatted text, and list recent chats.

import asyncio

from ferogram import Client, ParseMode

app = Client("me")


async def main():
    async with app:
        me = await app.get_me()
        print(f"Logged in as {me.full_name} (id={me.id})")

        message = await app.send_message("me", "hello from ferogram")
        await app.edit_message("me", message.id, "edited message")
        await app.send_message("me", "<b>bold</b> and <i>italic</i>", parse_mode=ParseMode.HTML)
        await app.send_message("me", "**bold** and _italic_", parse_mode=ParseMode.MARKDOWN)
        await app.delete_message(message.id)

        for dialog in await app.get_dialogs(limit=5):
            print(f"{dialog.title!r} unread={dialog.unread_count}")


asyncio.run(main())
