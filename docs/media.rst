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

Quality, sizes and thumbnails
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Both methods take ``quality`` to choose which version of the media you get, and
``thumb`` to get its thumbnail instead. Both ask Telegram for exactly that
version, so you only download the bytes you want.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - ``quality``
     - What you get
   * - ``"original"`` (default)
     - The media as sent. For a photo that is the largest size.
   * - ``"highest"``, ``"lowest"``
     - The best or the lightest version. For a photo, ``"lowest"`` is the
       smallest size Telegram serves.
   * - ``720`` or ``"720p"``
     - A video variant. The tallest one that is not taller than that, or the
       smallest if every one is taller.
   * - ``"m"``, ``"x"``, ...
     - A photo at exactly that size letter.

.. code-block:: python

   # a smaller photo
   await app.download_media(chat, message.id, "small.jpg", quality="m")

   # a 480p copy of a video, if Telegram has one that small
   await app.download_media(chat, message.id, "clip.mp4", quality=480)

   # the preview image of a video, audio file or document
   await app.download_media(chat, message.id, "preview.jpg", thumb=True)

A photo always has several sizes. A video has several only when Telegram
transcoded it, and a plain file has one, so ``quality`` does nothing for a plain
file. A height asked for on a video without variants downloads the video itself.
Naming a photo size that doesn't exist raises ``ValueError`` and lists the ones
that do. A photo has no thumbnail of its own, so ``thumb`` on a photo raises
``ValueError``. Ask for a smaller size with ``quality`` instead.

To see what a message offers, pass its raw media to ``available_qualities()`` and
``available_thumbs()``. Both list the options smallest first, and each entry has
the value to pass back:

.. code-block:: python

   media = message.raw["media"]

   available_qualities(media)
   # video: [{"width": 640, "height": 360, "size": 6000000}, ...]  use quality=360
   # photo: [{"type": "m", "width": 320, "height": 320, "size": 5000}, ...]  use quality="m"

   available_thumbs(media)
   # [{"type": "m", "width": 320, "height": 320, "size": 3000}, ...]  use thumb="m"

Sizes that Telegram stores inside the message itself, such as the tiny blurred
preview, can't be downloaded and are left out of these lists.

Profile photos
~~~~~~~~~~~~~~

``download_profile_photo()`` saves the current photo of a user, group or channel.
It works from the peer alone, so you don't need a message. It returns ``None`` when
there is no photo, or when Telegram doesn't show it to your account::

    path = await app.download_profile_photo("@durov", "avatar.jpg")
    small = await app.download_profile_photo(chat_id, "tiny.jpg", big=False)

``big=False`` is the small version that clients use as an avatar. Earlier profile
photos come from ``get_chat_photos()``, and you can save one with ``iter_download()``.

Albums
~~~~~~

An album is several messages that share a ``grouped_id``. ``get_media_group()``
takes any one of them and returns the whole album, oldest first, and
``Message.get_media_group()`` does the same from the message itself::

    for item in await message.get_media_group():
        await item.download(f"album/{item.id}")

A message that is not part of an album returns a list with only itself.

.. autofunction:: ferogram.available_qualities

.. autofunction:: ferogram.available_thumbs

.. autoclass:: ferogram.methods.media.download.DownloadMethods

Uploading
---------

.. autoclass:: ferogram.methods.media.upload.UploadMethods

Transfer control
----------------

.. autoclass:: ferogram.TransferHandle

.. autoclass:: ferogram.TransferLimits
