Examples
========

Short runnable scripts from the ``examples`` folder of the repository. Put your
``api_id`` and ``api_hash`` (from https://my.telegram.org) in the ``Client(...)``
call at the top, and your bot token in the bot examples, before running them.

Bots
----

echo_bot.py
~~~~~~~~~~~

Echo back incoming text messages.

.. literalinclude:: ../examples/echo_bot.py
   :language: python
   :lines: 15-

command_bot.py
~~~~~~~~~~~~~~

``/start`` and ``/help`` commands plus an inline button callback.

.. literalinclude:: ../examples/command_bot.py
   :language: python
   :lines: 15-

media_bot.py
~~~~~~~~~~~~

Chat actions, dice, and reacting to forwarded messages.

.. literalinclude:: ../examples/media_bot.py
   :language: python
   :lines: 15-

transfer.py
~~~~~~~~~~~

Download media with progress and a cancellable handle.

.. literalinclude:: ../examples/transfer.py
   :language: python
   :lines: 15-

search_bot.py
~~~~~~~~~~~~~

Searching messages in a chat and globally.

.. literalinclude:: ../examples/search_bot.py
   :language: python
   :lines: 15-

rich_message.py
~~~~~~~~~~~~~~~

Rich messages from Markdown or HTML, and drafts.

.. literalinclude:: ../examples/rich_message.py
   :language: python
   :lines: 15-

update_handlers.py
~~~~~~~~~~~~~~~~~~

One handler for each update type.

.. literalinclude:: ../examples/update_handlers.py
   :language: python
   :lines: 15-

Groups and admin
----------------

admin_tools.py
~~~~~~~~~~~~~~

Listing administrators, online count, unpinning all messages.

.. literalinclude:: ../examples/admin_tools.py
   :language: python
   :lines: 15-

group_management.py
~~~~~~~~~~~~~~~~~~~

Forum topics, polls and message translation.

.. literalinclude:: ../examples/group_management.py
   :language: python
   :lines: 15-

User accounts
-------------

send_hi.py
~~~~~~~~~~

The smallest user-session script: send "hi" to Saved Messages.

.. literalinclude:: ../examples/send_hi.py
   :language: python
   :lines: 15-

send_message.py
~~~~~~~~~~~~~~~

Text with HTML and Markdown, and listing dialogs.

.. literalinclude:: ../examples/send_message.py
   :language: python
   :lines: 15-

send_media.py
~~~~~~~~~~~~~

Sending a photo and a document.

.. literalinclude:: ../examples/send_media.py
   :language: python
   :lines: 15-

user_management.py
~~~~~~~~~~~~~~~~~~

Profile, contacts and full user info.

.. literalinclude:: ../examples/user_management.py
   :language: python
   :lines: 15-

userbot.py
~~~~~~~~~~

Handling private messages from a user account.

.. literalinclude:: ../examples/userbot.py
   :language: python
   :lines: 15-

Raw API
-------

raw_invoke.py
~~~~~~~~~~~~~

Calling any API method directly through ``app.raw``.

.. literalinclude:: ../examples/raw_invoke.py
   :language: python
   :lines: 15-
