Filters
=======

Filters decide which updates a handler receives. Pass them to an `on_*`
decorator and combine them with ``&``, ``|`` and ``~``:

.. code-block:: python

   @app.on_message(filters.private & filters.text & ~filters.command("start"))
   async def handler(client, message):
       ...

Message filters
---------------

These are ready to use as they are.

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Filter
     - Matches
   * - ``all_updates``
     - Every update.
   * - ``private``
     - Messages in a chat with a user.
   * - ``group``
     - Messages in a group or supergroup.
   * - ``channel``
     - Posts in a channel.
   * - ``text``
     - Messages that have text.
   * - ``media``
     - Messages that carry media.
   * - ``photo``, ``document``, ``video``, ``audio``, ``voice``, ``sticker``
     - Messages carrying that kind of media.
   * - ``incoming``, ``outgoing``
     - Messages sent by someone else, or by this account.
   * - ``mentioned``
     - Messages that mention this account.
   * - ``reply``
     - Messages that reply to another message.
   * - ``forwarded``
     - Forwarded messages.
   * - ``via_bot``
     - Messages sent through an inline bot.
   * - ``pinned``
     - Pinned messages.
   * - ``album``
     - Messages that belong to an album.
   * - ``scheduled``
     - Scheduled messages.

Update filters
--------------

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Filter
     - Matches
   * - ``online``, ``offline``
     - ``UserStatus`` updates for a user going online or offline.
   * - ``typing``
     - ``ChatActionUpdate`` updates where the action is ``"typing"``.

Filters that take arguments
---------------------------

.. autofunction:: ferogram.filters.command
.. autofunction:: ferogram.filters.regex
.. autofunction:: ferogram.filters.text_contains
.. autofunction:: ferogram.filters.startswith
.. autofunction:: ferogram.filters.endswith
.. autofunction:: ferogram.filters.user
.. autofunction:: ferogram.filters.chat
.. autofunction:: ferogram.filters.min_length
.. autofunction:: ferogram.filters.max_length
.. autofunction:: ferogram.filters.data
.. autofunction:: ferogram.filters.data_regex
.. autofunction:: ferogram.filters.data_startswith
.. autofunction:: ferogram.filters.inline
.. autofunction:: ferogram.filters.status
.. autofunction:: ferogram.filters.action
.. autofunction:: ferogram.filters.reaction
.. autofunction:: ferogram.filters.participant_action
.. autofunction:: ferogram.filters.update_type
.. autofunction:: ferogram.filters.poll_option

Building your own
-----------------

.. autoclass:: ferogram.filters.Filter
.. autofunction:: ferogram.filters.create
.. autofunction:: ferogram.filters.and_
.. autofunction:: ferogram.filters.or_
.. autofunction:: ferogram.filters.not_
