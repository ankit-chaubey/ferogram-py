Getting started
===============

This page takes you from nothing to a running client, and explains how login
and sessions work.

API credentials
---------------

Every client needs an ``api_id`` and an ``api_hash``. To get them, log in at
https://my.telegram.org and create an application under "API development
tools". Pass both to ``Client``, or set the ``API_ID`` and ``API_HASH``
environment variables and leave them out of your code.

A bot also needs a token from `@BotFather <https://t.me/BotFather>`_. Pass it
as ``bot_token`` or set ``BOT_TOKEN``.

Your first script
-----------------

.. code-block:: python

   import asyncio
   from ferogram import Client

   async def main():
       async with Client("my_account", api_id=123456, api_hash="abc...") as app:
           await app.send_message("me", "Hello from ferogram!")

   asyncio.run(main())

``async with`` starts the client and stops it again when the block ends. For a
script that only reacts to updates, register handlers and call ``app.run()``
instead. See :doc:`client`.

Logging in
----------

On the first start of a user account, the client asks for three things in the
terminal:

1. Your phone number, in international format.
2. The login code that Telegram sends to your other Telegram apps or by SMS.
3. Your two-step verification password, but only if the account has one.

You get three tries for the code. If the code has expired, the client asks
Telegram for a new one. To skip the questions, pass ``phone`` and ``password``
to ``Client``. Keep a password out of your source code, for example by reading
it from an environment variable.

A bot logs in with its token and is never asked for a code. See
:doc:`accounts`.

Sessions
--------

After a successful login the client saves a session. The name you pass as the
first argument becomes the file ``<name>.session`` in the working directory,
and the next start reuses it without asking anything.

Treat the session file like a password. Anyone who has it can use the account.

You can pass a session object instead of a name: ``FileSession``,
``MemorySession``, ``StringSession``, ``SqliteSession`` and ``CustomSession``
are all importable from ``ferogram``.

Session strings
^^^^^^^^^^^^^^^

A session string is a session as plain text, which is handy when you cannot keep
a file around, for example on a host with a read-only disk. Export it once after
you have logged in:

.. code-block:: python

   async with Client("my_account", api_id=123456, api_hash="abc...") as app:
       print(await app.export_session_string())

Then pass it as ``session_string`` on later runs. It takes priority over the
session name, and it needs no phone number or code:

.. code-block:: python

   app = Client(api_id=123456, api_hash="abc...", session_string="...")

Keep it as private as the session file.

Stopping and logging out
------------------------

``stop()``, and leaving an ``async with`` block, only disconnect. The session
stays valid and the next start continues where you left off.

``sign_out()`` logs the account out of Telegram. Use it when you want to end
the session for good.

To see the sessions that are logged in to an account, call
``get_authorizations()``. To end another one, pass its ``hash`` to
``terminate_session()``.

Where to go next
----------------

* :doc:`messages` for sending, reading and searching messages.
* :doc:`filters` for choosing which updates reach a handler.
* :doc:`errors` for what the errors mean and how to handle them.
