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

# Commands, an inline button and its callback.

from ferogram import Client, InlineButton, InlineKeyboard, filters

app = Client("bot", bot_token="123:TOKEN")

keyboard = InlineKeyboard()
keyboard.add_row([InlineButton.callback("Press me", "pressed")])


@app.on_message(filters.command("start"))
async def start(client, message):
    await message.reply("Hello! I run on ferogram.", reply_markup=keyboard)


@app.on_message(filters.command("help"))
async def show_help(client, message):
    await message.reply("Commands: /start /help")


@app.on_callback_query(filters.data("pressed"))
async def pressed(client, query):
    await query.answer("Pressed!")


app.run()
