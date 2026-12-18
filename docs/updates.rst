Updates
=======

Updates describe things that happen on Telegram. Register a handler for each
kind with the matching ``on_*`` decorator on the client. Every update keeps the
original TL dict in ``raw``.

.. list-table::
   :header-rows: 1
   :widths: 40 30 30

   * - Decorator
     - Handler receives
     - Page section
   * - ``on_message``
     - `Message`
     - :doc:`messages`
   * - ``on_edited_message``
     - `Message`
     - :doc:`messages`
   * - ``on_message_deleted``
     - `MessageDeletion`
     - Messages
   * - ``on_message_reaction``
     - `MessageReaction`
     - Messages
   * - ``on_poll_vote``
     - `PollVote`
     - Messages
   * - ``on_callback_query``
     - `CallbackQuery`
     - Bots and inline mode
   * - ``on_inline_query``
     - `InlineQuery`
     - Bots and inline mode
   * - ``on_inline_send``
     - `InlineSend`
     - Bots and inline mode
   * - ``on_user_status``
     - `UserStatus`
     - Presence
   * - ``on_chat_action``
     - `ChatActionUpdate`
     - Presence
   * - ``on_bot_stopped``
     - `BotStopped`
     - Presence
   * - ``on_participant_update``
     - `ParticipantUpdate`
     - Members and boosts
   * - ``on_join_request``
     - `JoinRequest`
     - Members and boosts
   * - ``on_chat_boost``
     - `ChatBoost`
     - Members and boosts
   * - ``on_shipping_query``
     - `ShippingQuery`
     - Payments
   * - ``on_pre_checkout_query``
     - `PreCheckoutQuery`
     - Payments
   * - ``on_raw_update``
     - `RawUpdate`
     - Base classes

Messages
--------

.. autoclass:: ferogram.updates.NewMessage

.. autoclass:: ferogram.updates.EditedMessage

.. autoclass:: ferogram.updates.MessageDeletion

.. autoclass:: ferogram.updates.MessageReaction

.. autoclass:: ferogram.updates.PollVote

Bots and inline mode
--------------------

.. autoclass:: ferogram.updates.CallbackQuery

.. autoclass:: ferogram.updates.InlineQuery

.. autoclass:: ferogram.updates.InlineSend

Presence
--------

.. autoclass:: ferogram.updates.UserStatus

.. autoclass:: ferogram.updates.ChatActionUpdate

.. autoclass:: ferogram.updates.BotStopped

Members and boosts
------------------

.. autoclass:: ferogram.updates.ParticipantUpdate

.. autoclass:: ferogram.updates.JoinRequest

.. autoclass:: ferogram.updates.ChatBoost

Payments
--------

.. autoclass:: ferogram.updates.ShippingQuery

.. autoclass:: ferogram.updates.PreCheckoutQuery

.. autoclass:: ferogram.updates.ShippingAddress

Base classes
------------

.. autoclass:: ferogram.updates.Update

.. autoclass:: ferogram.updates.RawUpdate
