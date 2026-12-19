Keyboards and callbacks
=======================

Bots can attach buttons to messages. There are two kinds: inline keyboards sit
under a message, and reply keyboards replace the user's regular keyboard. Both
are passed as ``reply_markup``.

An inline keyboard
------------------

.. code-block:: python

   from ferogram import InlineButton, InlineKeyboard

   kb = InlineKeyboard()
   kb.add_row([
       InlineButton.callback("Yes", "yes"),
       InlineButton.callback("No", "no"),
   ])
   kb.add_row([InlineButton.url("Docs", "https://example.com")])

   await app.send_message(chat_id, "Continue?", reply_markup=kb)

A row holds at most 8 buttons and a keyboard at most 100. Callback data is
limited to 64 bytes. Going over any of these limits raises ``ValueError``.

Handling button presses
-----------------------

A callback button sends its data back to the bot as a callback query. Handle it
with ``on_callback_query`` and a data filter:

.. code-block:: python

   from ferogram import filters

   @app.on_callback_query(filters.data("yes"))
   async def yes(client, query):
       await query.answer("Great!")

   @app.on_callback_query(filters.data("no"))
   async def no(client, query):
       await query.answer("Maybe next time", alert=True)

Always call ``query.answer()``. Until you do, Telegram shows a loading spinner
on the button. ``alert=True`` shows the text in a dialog instead of a short
notice.

``query.data`` is ``bytes``. ``filters.data()`` compares against a ``str``, and
``filters.data_startswith()`` and ``filters.data_regex()`` are there for data
that carries a value.

Editing the message
-------------------

Edit the message that holds the button to react to a press, and pass a new
keyboard to change the buttons:

.. code-block:: python

   @app.on_callback_query(filters.data("refresh"))
   async def refresh(client, query):
       await query.edit_message_text("Updated", reply_markup=kb)
       await query.answer()

Pagination
----------

Put the page number in the data and read it back in one handler:

.. code-block:: python

   PAGES = ["First page", "Second page", "Third page"]

   def page_keyboard(page: int) -> InlineKeyboard:
       kb = InlineKeyboard()
       row = []
       if page > 0:
           row.append(InlineButton.callback("Back", f"page:{page - 1}"))
       if page < len(PAGES) - 1:
           row.append(InlineButton.callback("Next", f"page:{page + 1}"))
       if row:
           kb.add_row(row)
       return kb

   @app.on_message(filters.command("pages"))
   async def pages(client, message):
       await message.reply(PAGES[0], reply_markup=page_keyboard(0))

   @app.on_callback_query(filters.data_startswith("page:"))
   async def turn(client, query):
       page = int(query.data.decode().split(":")[1])
       await query.edit_message_text(PAGES[page], reply_markup=page_keyboard(page))
       await query.answer()

Other inline buttons
--------------------

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Constructor
     - What the button does
   * - ``InlineButton.url(text, url)``
     - Opens a link.
   * - ``InlineButton.switch_inline(text, query)``
     - Starts inline mode in the current chat.
   * - ``InlineButton.switch_elsewhere(text, query)``
     - Starts inline mode in a chat the user picks.
   * - ``InlineButton.copy_text(text, copy_text)``
     - Copies text to the clipboard.
   * - ``InlineButton.mini_app(text, url)``
     - Opens a mini app.
   * - ``InlineButton.game(text)``, ``InlineButton.buy(text)``
     - Launches a game or pays an invoice. Only valid on game and invoice
       messages.

Reply keyboards
---------------

A reply keyboard replaces the user's keyboard. Tapping a button sends its label
as an ordinary message, so you handle it with a message handler:

.. code-block:: python

   from ferogram import ReplyButton, ReplyKeyboard, RemoveKeyboard

   kb = ReplyKeyboard(resize=True, placeholder="Choose one")
   kb.add_row([ReplyButton.text("Settings"), ReplyButton.text("Help")])
   kb.add_row([ReplyButton.request_phone("Share my number")])

   await message.reply("Menu", reply_markup=kb)

   @app.on_message(filters.regex(r"^Settings$"))
   async def settings(client, message):
       await message.reply("Opening settings", reply_markup=RemoveKeyboard())

``single_use=True`` hides the keyboard after one press, and ``selective=True``
shows it only to the users mentioned in the message. ``RemoveKeyboard()`` takes
the keyboard away. ``ForceReply()`` makes Telegram open the reply box for your
message.

See :doc:`bots` for the full reference of every keyboard class.

Pressing buttons from a user account
------------------------------------

A user account can press the buttons of a message that a bot sent, the same as
tapping them in the app. ``Message.click()`` finds the button by position, by
``(row, column)``, by its text or by its callback data::

   answer = await message.click("Next")
   print(answer.message, answer.alert)

   await message.click(data="page:2")

A callback button returns the bot's ``CallbackAnswer``, a URL button returns its
URL, and a button of a reply keyboard sends its text. To press a button of a message
you only know by ID, use ``request_callback_answer(chat, message_id, data)``.
