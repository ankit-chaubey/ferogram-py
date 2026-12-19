Inline mode
===========

In inline mode a user types ``@yourbot something`` in any chat and picks a result
from a list. The chosen result is sent to that chat. Your bot answers each query
with a list of results.

Turn it on
----------

Inline mode is off until you enable it. In `@BotFather <https://t.me/BotFather>`_
send ``/setinline``, choose the bot and set the placeholder text. If you also want
to know which result a user picked, send ``/setinlinefeedback`` and enable it.

Answer queries
--------------

Register a handler with ``on_inline_query`` and answer with a list of results.
``filters.inline()`` with no argument matches every query:

.. code-block:: python

   from ferogram import Client, InlineArticle, filters

   app = Client("mybot", api_id=123456, api_hash="abc...", bot_token="123:TOKEN")

   @app.on_inline_query(filters.inline())
   async def search(client, query):
       await query.answer([
           InlineArticle(
               id="1",
               title="Say hello",
               description="Sends a greeting",
               message_text="Hello from my bot!",
           ),
       ])

   app.run()

``query.query`` is the text the user typed after the bot's username, and it is
empty when they have only typed the username. Each result needs an ``id`` of
your own. Picking a result sends its ``message_text``.

Result types
------------

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Class
     - Sends
   * - ``InlineArticle``
     - A text message. ``description``, ``url`` and ``thumb_url`` are optional.
   * - ``InlinePhoto``
     - A photo from ``photo_url``. Give ``photo_width`` and ``photo_height``.
   * - ``InlineDocument``
     - A file from ``document_url`` with its ``mime_type``.

Each one takes an optional ``reply_markup``, so a result can carry buttons.

For a quick list of plain text answers, ``answer_inline_query_articles()`` takes
``(title, description, message_text)`` tuples.

Caching
-------

Telegram caches answers for ``cache_time`` seconds, 300 by default. While you
are developing, set ``cache_time=0`` so you see changes at once. When the answer
depends on who is asking, pass ``is_personal=True`` so Telegram caches it per
user.

More results
------------

Return a page at a time. Set ``next_offset`` on the answer, and Telegram sends it
back as ``query.offset`` when the user scrolls to the end:

.. code-block:: python

   WORDS = ["apple", "apricot", "banana", "cherry", "grape", "lemon", "mango"]
   PAGE = 3

   @app.on_inline_query(filters.inline())
   async def search(client, query):
       text = query.query.strip().lower()
       found = [w for w in WORDS if text in w]
       start = int(query.offset or 0)
       end = start + PAGE

       results = [
           InlineArticle(id=w, title=w.title(), message_text=w)
           for w in found[start:end]
       ]
       await query.answer(
           results,
           cache_time=0,
           next_offset=str(end) if end < len(found) else None,
       )

A button that opens the bot
---------------------------

``switch_pm`` is a ``(text, start_parameter)`` tuple. It shows a button above the
results that opens a private chat with the bot and starts it with that parameter.
It is handy for asking the user to log in:

.. code-block:: python

   await query.answer(results, switch_pm=("Log in first", "login"))

Know which result was chosen
----------------------------

With inline feedback enabled in BotFather, ``on_inline_send`` runs when a user
picks a result:

.. code-block:: python

   @app.on_inline_send()
   async def chosen(client, result):
       print(result.sender_id, "picked", result.result_id)

``result.result_id`` is the ``id`` you gave the result.

Edit a message sent through inline mode
---------------------------------------

Messages sent through inline mode have no chat and message ID that you can use,
so ``edit_message()`` does not work on them. Give the result a callback button.
When it is pressed, the callback query carries an ``inline_message_id``, and
``edit_inline_message()`` uses it:

.. code-block:: python

   from ferogram import InlineButton, InlineKeyboard

   kb = InlineKeyboard()
   kb.add_row([InlineButton.callback("Like", "like")])

   # In the answer:
   InlineArticle(id="1", title="Post", message_text="Do you like it?", reply_markup=kb)

   @app.on_callback_query(filters.data("like"))
   async def like(client, query):
       if query.inline_message_id:
           await client.edit_inline_message(query.inline_message_id, "Liked!")
       await query.answer()

For ``message_id``, an inline message has ``0``, which is how you tell it apart
from a message in a chat. See :doc:`keyboards` for buttons and callbacks.

Ask another bot
---------------

A user account can run an inline query against any bot, the same as typing
``@bot query`` in a chat, and send one of the results::

   results = await app.get_inline_bot_results("@gif", "cats", chat)
   for r in results:
       print(r.id, r.type, r.title)

   await results.send(0)                 # send the first result to chat
   await results.send("abc", peer="me")  # or pick one by ID and send it elsewhere

``results.next_offset`` is the ``offset`` for the next page. ``send_inline_bot_result()``
does the same from a ``query_id`` and a result ID.
