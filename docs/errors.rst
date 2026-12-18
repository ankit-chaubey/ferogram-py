Errors
======

.. autoclass:: ferogram.RpcError
.. autoclass:: ferogram.FloodWait
.. autofunction:: ferogram.retry_flood

``BadRequest``, ``Unauthorized``, ``Forbidden``, ``NotAcceptable`` and
``ServerError`` are subclasses of ``RpcError`` that match Telegram's error
classes. ``ferogram.errors`` also has subclasses for common error names such
as ``PeerIdInvalid`` and ``MessageNotModified``.
