Bot or user account
===================

ferogram signs in as either a user account or a bot. The arguments you give
``Client`` decide which one.

Signing in
----------

.. list-table::
   :header-rows: 1
   :widths: 20 40 40

   * -
     - Bot
     - User account
   * - You pass
     - ``bot_token``, or set ``BOT_TOKEN``
     - Nothing extra. The client asks for a phone number and code.
   * - Where it comes from
     - `@BotFather <https://t.me/BotFather>`_
     - Your own Telegram account
   * - Login prompts
     - None
     - Phone, code and the 2FA password if there is one

When ``bot_token`` is set, the client signs in as that bot and never asks for a
phone number. See :doc:`getting-started` for sessions.

Which one am I signed in as?
----------------------------

.. code-block:: python

   me = await app.get_me()
   print(me.is_bot, me.username)

What changes in your code
-------------------------

Most client methods and handlers are the same for both. The methods on the
:doc:`bots` page are meant for bots: answering callback queries and inline
queries, setting the command list, sending invoices and so on. Their handlers
are ``on_callback_query``, ``on_inline_query`` and ``on_inline_send``.

Methods about your own account, such as the contact list, privacy settings and
the login sessions of the account, only make sense for a user account.

Telegram decides which methods each kind of account may call. If you call one
that is not allowed for the account you are using, the call raises an error. See
:doc:`errors` for how to catch it.
