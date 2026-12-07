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

# Search a chat or all chats: /search <query> and /gsearch <query>.

from ferogram import Client, filters

app = Client("bot", bot_token="123:TOKEN")


@app.on_message(filters.command("search"))
async def search(client, message):
    if not message.args:
        return await message.reply("Usage: /search <query>")
    found = await client.search_messages(message.chat_id, message.args, limit=5)
    lines = [f"[{m.id}] {m.text[:80]}" for m in found]
    await message.reply("\n".join(lines) or "No results.")


@app.on_message(filters.command("gsearch"))
async def global_search(client, message):
    if not message.args:
        return await message.reply("Usage: /gsearch <query>")
    found = await client.search_global(message.args, limit=5)
    lines = [f"[{m.chat_id}/{m.id}] {m.text[:60]}" for m in found]
    await message.reply("\n".join(lines) or "No results.")


app.run()
