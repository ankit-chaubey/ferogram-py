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

# Rich messages: headings, lists, tables and code from Markdown or HTML.

import asyncio

from ferogram import Client

app = Client("bot", bot_token="123:TOKEN")
CHAT = "@your_chat"

MARKDOWN = """
# Release notes

- **Bold**, _italic_, `code` and ||spoiler||
- [x] Typed API

| Feature | Status |
|:--------|:------:|
| Tables  | yes    |

> Quote
"""

HTML = "<h1>Release notes</h1><ul><li><b>Bold</b> and <i>italic</i></li></ul>"


async def main():
    async with app:
        await app.send_rich_message(CHAT, MARKDOWN, mode="markdown")
        await app.send_rich_message(CHAT, HTML, mode="html")

        for draft in ("# Working...", "# Working...\n\nHalf way.", "# Done"):
            await app.send_rich_message_draft(CHAT, draft, draft_id=1)
            await asyncio.sleep(1)
        await app.send_rich_message(CHAT, "# Done")


asyncio.run(main())
