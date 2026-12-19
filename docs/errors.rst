Errors
======

.. autoclass:: ferogram.RpcError
.. autoclass:: ferogram.FloodWait
.. autofunction:: ferogram.retry_flood

Every error that Telegram returns is raised as ``RpcError`` or one of its
subclasses. ``code`` is the numeric code, ``name`` is the error name such as
``PEER_ID_INVALID``, and ``value`` is the number in names like
``FLOOD_WAIT_30``. Catch the specific subclass you expect and let everything
else fall through:

.. code-block:: python

   from ferogram import errors

   try:
       await app.edit_message(chat, message_id, "new text")
   except errors.MessageNotModified:
       pass
   except errors.RpcError as e:
       print(e.code, e.name)

Error classes by code
---------------------

.. list-table::
   :header-rows: 1
   :widths: 25 15 60

   * - Class
     - Code
     - Meaning
   * - ``BadRequest``
     - 400
     - The request was wrong. The error name says how.
   * - ``Unauthorized``
     - 401
     - The session is not authorized, for example because it expired.
   * - ``Forbidden``
     - 403
     - The account is not allowed to do this.
   * - ``NotAcceptable``
     - 406
     - Telegram refused the request. Unlike ``BadRequest``, an app is not
       expected to show it to the user.
   * - ``ServerError``
     - 500
     - An internal error on Telegram's side. Trying again later usually helps.
   * - ``FloodWait``
     - 420
     - You are sending too fast. ``seconds`` says how long to wait.

Common errors
-------------

These classes exist so that you can catch them by name. An error without its own
class is still raised as the matching class from the table above, chosen by its
code.

.. list-table::
   :header-rows: 1
   :widths: 30 20 50

   * - Class
     - Subclass of
     - Raised when
   * - ``PeerIdInvalid``
     - ``BadRequest``
     - The peer ID is invalid, or Telegram has no record of the peer for this
       account.
   * - ``UsernameNotOccupied``
     - ``BadRequest``
     - No one uses the username.
   * - ``UsernameInvalid``
     - ``BadRequest``
     - The username is not valid.
   * - ``MessageIdInvalid``
     - ``BadRequest``
     - The message ID is invalid.
   * - ``MessageNotModified``
     - ``BadRequest``
     - An edit would leave the message as it is.
   * - ``MessageEmpty``
     - ``BadRequest``
     - The message has no content.
   * - ``ChatAdminRequired``
     - ``BadRequest``
     - The action needs admin rights in the chat.
   * - ``UserNotParticipant``
     - ``BadRequest``
     - The user is not a member of the chat.
   * - ``AuthKeyUnregistered``
     - ``Unauthorized``
     - Telegram does not know the session's auth key, usually because the
       session was ended. Log in again.
   * - ``SessionRevoked``
     - ``Unauthorized``
     - The session was ended, for example from another device.
   * - ``SessionExpired``
     - ``Unauthorized``
     - The session has expired.
   * - ``SessionPasswordNeeded``
     - ``Unauthorized``
     - The account uses two-step verification and needs its password.
   * - ``UserDeactivated``
     - ``Unauthorized``
     - The account was deleted or deactivated.
   * - ``ChatWriteForbidden``
     - ``Forbidden``
     - The account can't send messages to the chat.
   * - ``UserIsBlocked``
     - ``Forbidden``
     - The user has blocked this account.

Flood waits
-----------

``FloodWait`` covers ``FLOOD_WAIT``, ``FLOOD_PREMIUM_WAIT``, ``SLOWMODE_WAIT``
and ``FLOOD_TEST_PHONE_WAIT``. Waits up to the client's
``flood_sleep_threshold`` are slept through for you, so you only see the longer
ones. Use ``retry_flood()`` to retry a call after the wait.

In handlers
-----------

An exception that escapes a handler is logged and the client keeps running, so
one failing call does not stop your bot. Catch the errors you expect close to the
call. Messaging users is the usual place for them:

.. code-block:: python

   from ferogram import errors, retry_flood

   async def notify(app, user_id, text):
       try:
           await retry_flood(lambda: app.send_message(user_id, text))
       except errors.UserIsBlocked:
           pass  # the user blocked the bot
       except errors.PeerIdInvalid:
           pass  # the account has never seen this user

Raw calls through ``app.raw`` and ``app.invoke()`` raise the same errors, see
:doc:`raw`.
