Handlers and filters
====================

A handler is a function that runs when an update arrives. You register it with
one of the ``on_*`` decorators and use filters to say which updates it wants.

Your first handler
------------------

.. code-block:: python

   from ferogram import Client, filters

   app = Client("mybot", api_id=123456, api_hash="abc...", bot_token="123:TOKEN")

   @app.on_message(filters.private & filters.text)
   async def echo(client, message):
       await message.reply(message.text)

   app.run()

A handler is called with the client and the update. It can be a plain function
or a coroutine. For ``on_message`` the update is a :class:`~ferogram.Message`
that is bound to the client, so ``message.reply()`` and friends work. Other
handler types receive their own update objects, listed on :doc:`updates`.

Combining filters
-----------------

Filters combine with ``&`` (and), ``|`` (or) and ``~`` (not):

.. code-block:: python

   # photos or documents, in private chats only
   @app.on_message(filters.private & (filters.photo | filters.document))
   async def files(client, message): ...

   # any text that is not the /start command
   @app.on_message(filters.text & ~filters.command("start"))
   async def other_text(client, message): ...

Several filters can also be passed as separate arguments. All of them must
pass. Filters that take arguments, such as ``command``, ``regex`` and ``user``,
are listed on :doc:`filters`.

Commands and their arguments
----------------------------

``filters.command`` matches a message that starts with a command, and
``message.args`` holds the text after it:

.. code-block:: python

   @app.on_message(filters.command("echo"))
   async def echo_args(client, message):
       await message.reply(message.args or "Nothing to echo")

``/echo@mybot hi`` matches when ``mybot`` is your own username. A command
addressed to another bot is ignored.

Restricting a handler to some users
-----------------------------------

.. code-block:: python

   ADMINS = [111, 222]

   @app.on_message(filters.command("ban") & filters.user(*ADMINS))
   async def ban(client, message): ...

Groups: which handlers run
--------------------------

Handlers are put in groups, and ``group`` is a number that defaults to ``0``.
Groups run from the lowest number to the highest. **In each group only the first
handler whose filters pass runs.** That makes a group like an ``if / elif``
chain. To have two handlers see the same message, put them in different groups:

.. code-block:: python

   @app.on_message(group=-1)
   async def log_everything(client, message):
       print(message.chat_id, message.text)

   @app.on_message(filters.command("start"))
   async def start(client, message): ...

   @app.on_message(filters.private)
   async def any_private(client, message): ...

For ``/start`` in a private chat, ``log_everything`` runs, then ``start``. The
``any_private`` handler is skipped because ``start`` already ran in group 0.

Stopping and continuing
-----------------------

Raise ``StopPropagation`` to skip every remaining group. Raise
``ContinuePropagation`` to let the next handler in the same group run as well:

.. code-block:: python

   from ferogram import StopPropagation

   @app.on_message(filters.command("stop"), group=-1)
   async def stop_here(client, message):
       await message.reply("Stopped.")
       raise StopPropagation

Custom filters
--------------

``filters.create`` turns a function into a filter, so it works with ``&``,
``|`` and ``~``. The function takes the update and returns true or false. It
can be a coroutine:

.. code-block:: python

   async def is_known_user(message):
       return await db.has_user(message.sender_id)

   known = filters.create(is_known_user, "known")

   @app.on_message(filters.private & known)
   async def handler(client, message): ...

Errors inside handlers
----------------------

If a handler raises, the error is logged and the client keeps running. The
remaining handlers of that group are skipped, and later groups still run. Catch
the errors you expect inside the handler, see :doc:`errors`.

Adding and removing handlers at runtime
---------------------------------------

The decorators are shortcuts for ``add_handler()``. ``remove_handler()`` takes
a handler out again:

.. code-block:: python

   app.add_handler("message", my_handler, filters.private)
   app.remove_handler("message", my_handler)

See :doc:`client` for the full list of handler types.
