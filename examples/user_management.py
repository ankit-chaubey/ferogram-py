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
        me = await app.get_me()
        print(f"Logged in as {me.full_name} (@{me.username})")

        await app.set_online()

        contacts = await app.get_contacts()
        for contact in contacts[:5]:
            print(f"Contact: {contact.full_name}")

        if contacts:
            full = await app.get_user_full(contacts[0].id)
            print(f"Bio: {full.about or 'no bio'}")

        await app.set_profile(about="Built with ferogram.")


asyncio.run(main())
