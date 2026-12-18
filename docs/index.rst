ferogram
========

Asynchronous Telegram MTProto framework for users and bots, powered by a Rust core.

.. code-block:: python

   from ferogram import Client, filters

   app = Client("mybot", api_id=0, api_hash="", bot_token="123:TOKEN")

   @app.on_message(filters.command("start"))
   async def start(client, message):
       await message.reply("Hello!")

   app.run()

Install with ``pip install ferogram``. Source is on
`GitHub <https://github.com/ankit-chaubey/ferogram-py>`_.

.. toctree::
   :maxdepth: 2
   :caption: API reference

   client
   messages
   media
   chats
   bots
   types
   updates
   filters
   errors
