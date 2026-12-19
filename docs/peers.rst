Peers and IDs
=============

A peer is anything you can send a message to: a user, a basic group, a supergroup
or a channel. Methods that take a ``peer`` accept all of the forms below.

What you can pass
-----------------

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Form
     - Example
   * - Yourself
     - ``"me"``
   * - Username
     - ``"@durov"`` or ``"durov"``
   * - Link
     - ``"https://t.me/durov"``, ``"t.me/durov/123"``, ``"https://t.me/c/1234567890/5"``, ``"tg://resolve?domain=durov"``
   * - Phone number
     - ``"+15551234567"``
   * - Numeric ID
     - ``777000``, ``-4012345`` or ``-1001234567890``
   * - An object
     - a ``User`` or ``Chat``, or a TL input peer dict

A phone number only resolves if the person allows it in their privacy settings.
Invite links (``t.me/+...``) do not name a chat you can address. Join with
``join_invite_link()`` first and use the chat you get back.

Numeric IDs
-----------

The sign and size of an ID tell you what it is:

* A positive number is a user or a bot.
* A negative number up to ``-1000000000`` is a basic group.
* A negative number starting with ``-100`` is a supergroup or a channel. The
  channel's own ID is the part after ``-100``, so ``-1001234567890`` is channel
  ``1234567890``. A ``t.me/c/1234567890/5`` link uses the same number.

``Message.chat_id`` and the ``id`` of a ``Chat`` or ``User`` already come in this form, so
you can pass them back as they are.

Message IDs are not the same kind of number everywhere. In private chats and
basic groups they count across all of those chats, and in a channel or
supergroup they count inside that one chat. That is why ``delete_message()`` asks
for a ``peer``: without it the ID could match an unrelated message.

Access hashes and the peer cache
--------------------------------

To talk to a user or channel Telegram wants its ID and a secret number called the
access hash. ferogram collects these from everything it receives, such as
messages, dialogs and member lists, and keeps them in a cache that is saved with
the session. After a restart the cache is loaded again.

A username, a link or a phone number always works, because resolving it also
returns the access hash. A bare numeric ID only works if the account has seen that
peer before. If you start from a new session and want to use numeric IDs, load your
chats once::

    await app.warm_peer_cache_from_dialogs()

Usernames that were resolved are remembered for ten minutes, so sending to the
same ``@name`` in a loop makes one lookup.

Getting the object behind a peer
--------------------------------

``get_entity()`` takes any of the forms above and returns a ``User`` or a ``Chat``.
Pass a list to fetch several at once::

    user = await app.get_entity("@durov")
    chat, other = await app.get_entity(["t.me/telegram", -1001234567890])

If an ID does not work, see :doc:`faq`.
