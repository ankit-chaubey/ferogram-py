Media
=====

Sending
-------

``send_file()`` is the one method behind the media shortcuts. The ``file`` can be
a path, a URL, ``bytes``, a binary file object, a ``Message``, ``Photo`` or
``Document`` you already have, or a list of those for an album::

    await app.send_file("me", "photo.jpg", "a caption")
    await app.send_file("me", "https://example.com/cat.png")
    await app.send_file("me", ["a.jpg", "b.jpg", "c.mp4"], "holiday")
    await app.send_file("me", data, file_name="report.pdf")
    await app.send_file("me", message)

The type comes from the content. ``force_document=True``, ``voice_note=True``,
``video_note=True`` and ``animation=True`` change it, and ``send_photo()``,
``send_video()``, ``send_document()``, ``send_audio()``, ``send_voice()`` and
``send_sticker()`` fix it. To copy a message without the "forwarded from" header
use ``forward_messages(..., drop_author=True)``.

.. autoclass:: ferogram.methods.media.send.SendMediaMethods

Downloading
-----------

``download_media()`` saves a file with several connections at once and is the
fastest way to get a whole file onto disk. ``iter_download()`` streams it instead,
as chunks of ``bytes``, so you can process or serve a file without writing it
anywhere. It can start at any byte and read a fixed length::

    async for chunk in app.iter_download(message):
        out.write(chunk)

    # bytes 1000000 to 1999999 only
    async for chunk in app.iter_download(message, offset=1_000_000, limit=1_000_000):
        ...

.. autoclass:: ferogram.methods.media.download.DownloadMethods

Uploading
---------

.. autoclass:: ferogram.methods.media.upload.UploadMethods

Transfer control
----------------

.. autoclass:: ferogram.TransferHandle

.. autoclass:: ferogram.TransferLimits
