ferogram
========

An elegant, modern and asynchronous Telegram MTProto framework for Python.
Build user clients and bots on a fast Rust core.

.. code-block:: python

   import asyncio
   from ferogram import Client

   async def main():
       async with Client("my_account", api_id=123456, api_hash="abc...") as app:
           await app.send_message("me", "Hello from ferogram!")

   asyncio.run(main())

The first run asks for your phone number and login code, then sends the
message to your Saved Messages. Later runs reuse the saved session. To run a
bot instead, pass ``bot_token="123:TOKEN"``.

Install
-------

.. code-block:: bash

   pip install ferogram

The source code is on `GitHub <https://github.com/ankit-chaubey/ferogram-py>`_.

Where to start
--------------

.. grid:: 1 1 2 3
   :gutter: 3

   .. grid-item-card:: Getting started
      :link: getting-started
      :link-type: doc

      API credentials, login, sessions and session strings.

   .. grid-item-card:: Handlers and filters
      :link: handlers
      :link-type: doc

      Register handlers, combine filters and control which handler runs.

   .. grid-item-card:: Keyboards and callbacks
      :link: keyboards
      :link-type: doc

      Inline and reply keyboards, button presses and pagination.

   .. grid-item-card:: Inline mode
      :link: inline
      :link-type: doc

      Answer inline queries, page through results and edit inline messages.

   .. grid-item-card:: Running in production
      :link: deployment
      :link-type: doc

      Logging, clean shutdown, missed updates, proxies and services.

   .. grid-item-card:: Examples
      :link: examples
      :link-type: doc

      Runnable scripts for bots, groups and user accounts.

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

   .. grid-item-card:: Raw API
      :link: raw
      :link-type: doc

      Call any Telegram method, including ones the library has no helper for.

.. toctree::
   :maxdepth: 2
   :caption: Guide
   :hidden:

   getting-started
   accounts
   peers
   formatting
   handlers
   keyboards
   inline
   deployment
   examples
   faq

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
   raw
