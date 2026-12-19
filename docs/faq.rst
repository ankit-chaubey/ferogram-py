FAQ
===

PEER_ID_INVALID
---------------

Telegram answers ``PEER_ID_INVALID`` when you address a user or channel it cannot
identify. Almost always it means the account has no access hash for that peer, so
the numeric ID alone is not enough. Things to try, in this order:

1. Use a username or a link instead of the ID: ``"@name"`` or ``"https://t.me/name"``.
   Resolving it also gives ferogram the access hash.
2. On a fresh session, load your chats first with
   ``await app.warm_peer_cache_from_dialogs()``, then use the ID.
3. Make sure the account has met the peer. You can address a user or a private
   channel by ID only after you got a message from it, saw it in a chat or joined it.
4. Check the form of the ID. Supergroups and channels need the ``-100`` prefix, for
   example ``-1001234567890``. ``message.chat_id`` is already correct.
5. A bot cannot look up a user by ID until that user has written to the bot or
   started it.

``ValueError: User 123 not found`` comes from ferogram, not Telegram, when it asked
for a user ID and nobody answered. The causes and fixes are the same. See
:doc:`peers` for how IDs and access hashes work.

FILE_REFERENCE_EXPIRED
----------------------

Sending a ``Message``, ``Photo`` or ``Document`` again with ``send_file()`` reuses
the file on Telegram's servers. The reference to that file expires after a while.
Fetch the message again with ``get_messages_by_id()`` and send the fresh object.
