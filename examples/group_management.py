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

# Group tools: forum topics, translation and polls.

from ferogram import Client, filters

app = Client("bot", bot_token="123:TOKEN")


@app.on_message(filters.command("newtopic"))
async def new_topic(client, message):
    if not message.args:
        return await message.reply("Usage: /newtopic <title>")
    await client.create_forum_topic(message.chat_id, message.args)
    await message.reply(f"Topic created: {message.args}")


@app.on_message(filters.command("translate"), filters.reply)
async def translate(client, message):
    texts = await client.translate_messages(
        message.chat_id, [message.reply_to_message_id], message.args or "en",
    )
    await message.reply(texts[0] if texts else "Could not translate.")


@app.on_message(filters.command("poll"))
async def poll(client, message):
    await client.send_poll(message.chat_id, "Best language?", ["Python", "Rust", "Go", "Other"])


app.run()
