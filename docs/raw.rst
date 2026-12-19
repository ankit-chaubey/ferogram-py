Raw API
=======

The high-level methods cover the common parts of Telegram. Everything else,
including features newer than the library, is reachable through the raw API,
which exposes every method of Telegram's TL schema. ``ferogram.raw`` is generated
from ``schema/api.tl``, and ``raw.LAYER`` tells you which layer that is.

Finding a method
----------------

Telegram's `API reference <https://core.telegram.org/methods>`_ lists every
method by its TL name, such as ``messages.getHistory``. In ferogram that becomes
``messages.GetHistory``: the namespace stays as it is and the method name starts
with a capital letter. Argument names are the same as in the reference.

Three ways to call
------------------

All three send the same request. Pick the one that fits.

**1. Through the client proxy** (easiest)

.. code-block:: python

   result = await app.raw.messages.GetHistory(peer="me", limit=5)

   for msg in result["messages"]:
       print(msg["id"], msg.get("message"))

Peer arguments accept what the high-level methods accept: ``"@name"``, ``"me"``,
an integer ID or a ``User`` / ``Chat``. They are resolved for you, also for
user and channel arguments such as ``users.GetFullUser(id="@name")``.

Arguments you leave out are filled in where that is safe. Required numbers
become ``0``, required strings ``""``, required lists ``[]``, and
``random_id`` is generated. Optional arguments stay unset. Required arguments
that are objects, such as an input media, have to be given.

**2. Typed objects**

.. code-block:: python

   from ferogram import raw

   config = await app.invoke(raw.functions.help.GetConfig())

   history = await app(raw.functions.messages.GetHistory(
       peer=raw.types.InputPeerSelf(),
       offset_id=0, offset_date=0, add_offset=0,
       limit=5, max_id=0, min_id=0, hash=0,
   ))

``await app(request)`` is the same as ``await app.invoke(request)``.

Here nothing is filled in or resolved. Every argument that is not optional is
required, and a peer has to be an ``Input*`` object such as
``raw.types.InputPeerChannel(channel_id=..., access_hash=...)``. Optional
arguments default to ``None``. Objects live in ``raw.types``, requests in
``raw.functions``, and both follow the namespaces of the schema, for example
``raw.types.messages`` and ``raw.functions.messages``.

**3. Plain dicts**

.. code-block:: python

   result = await app.invoke({
       "_": "users.getUsers",
       "id": [{"_": "inputUserSelf"}],
   })

The ``"_"`` key holds the TL name with a lowercase first letter, and nested
objects are dicts with their own ``"_"``. As with typed objects, every required
field has to be present and nothing is resolved. Optional fields can be left
out.

Other ways to import
--------------------

Requests and objects can also be imported by name, without the namespace:

.. code-block:: python

   from ferogram.raw.api.functions import GetHistory
   from ferogram.raw.api.types import InputPeerSelf

   raw.functions.GetHistory   # the same as raw.functions.messages.GetHistory

These are the same classes as the namespaced ones, but prefer the namespaced
form. A plain name that exists in more than one namespace is refused, because it
could mean either one. ``raw.functions.CheckUsername``, for example, exists in
``account``, ``bots`` and ``channels``, so it raises ``AttributeError`` and names
the three. Use ``raw.functions.account.CheckUsername`` or the namespace you mean.

For types, the plain name is the type that has no namespace. ``raw.types.Photo``
is the ordinary ``Photo``, and the one in ``photos`` is ``raw.types.photos.Photo``.

On the proxy, method names must be capitalised (``GetHistory``, not
``getHistory``) and arguments must be keywords.

Results
-------

A result is a dict. ``"_"`` is the TL constructor name, lists hold dicts, and
fields that Telegram did not set are missing, so read optional ones with
``.get()``:

.. code-block:: python

   result = await app.raw.messages.GetHistory(peer="@durov", limit=3)
   print(result["_"])                        # e.g. "messages.channelMessages"
   for msg in result["messages"]:
       print(msg["id"], msg.get("message", ""))
   users = {u["id"]: u for u in result["users"]}

Users and chats found in a result are added to the client's cache, so you can
use them in later calls by username or ID.

To get the friendly object for a raw message dict, use ``Message.from_tl``. The
object it returns is not bound to a client, so helpers like ``reply()`` raise
``RuntimeError``. It is for reading fields.

.. code-block:: python

   from ferogram import Message

   for raw_msg in result["messages"]:
       msg = Message.from_tl(raw_msg)
       print(msg.id, msg.text)

Errors
------

Raw calls raise the same typed errors as the high-level methods. All of them
subclass ``RpcError``, so you can catch the specific one or the base class:

.. code-block:: python

   import asyncio
   from ferogram.errors import FloodWait, PeerIdInvalid

   try:
       await app.raw.messages.GetHistory(peer=123, limit=5)
   except FloodWait as e:
       await asyncio.sleep(e.seconds)
   except PeerIdInvalid:
       print("unknown peer")

Data center migrations and ``AUTH_RESTART`` are handled for you as well.

.. warning::

   The raw API has no safety checks. Methods like ``account.DeleteAccount``
   and ``auth.LogOut`` do exactly what they say.

Reference
---------

.. automethod:: ferogram.Client.invoke
   :no-index:

.. autoclass:: ferogram.raw.proxy.RawProxy
