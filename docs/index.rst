ferogram
========

An elegant, modern and asynchronous Telegram MTProto framework for Python.
Build user clients and bots on a fast Rust core.

.. code-block:: python

   from ferogram import Client, filters

   app = Client(
       "mybot",
       api_id=0,
       api_hash="",
       bot_token="123:TOKEN",
   )

   @app.on_message(filters.command("start"))
   async def start(client, message):
       await message.reply("Hello!")

   app.run()

Install
-------

.. code-block:: bash

   pip install ferogram

The source code is on `GitHub <https://github.com/ankit-chaubey/ferogram-py>`_.

Where to start
--------------

.. grid:: 1 1 2 3
   :gutter: 3

   .. grid-item-card:: Client
      :link: client
      :link-type: doc

      Create a client, log in, run it and register handlers.

   .. grid-item-card:: Messages
      :link: messages
      :link-type: doc

      Send, edit, delete and read message history.

   .. grid-item-card:: Filters
      :link: filters
      :link-type: doc

      Choose which updates reach a handler and combine them.

   .. grid-item-card:: Media
      :link: media
      :link-type: doc

      Upload and download photos, documents, video and audio.

   .. grid-item-card:: Bots
      :link: bots
      :link-type: doc

      Inline queries, callbacks and bot-only features.

   .. grid-item-card:: Types
      :link: types
      :link-type: doc

      Messages, chats, users and the other objects you receive.

.. toctree::
   :maxdepth: 2
   :caption: API reference
   :hidden:

   client
   messages
   media
   chats
   bots
   types
   updates
   filters
   errors
