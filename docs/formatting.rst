Text formatting
===============

Message text can carry bold, italic, links and more. Choose how your text is read
with ``parse_mode``, either for one call or as the default of the client::

    from ferogram import Client, ParseMode

    app = Client("me", api_id=123456, api_hash="abc...", parse_mode="html")

    await app.send_message("me", "<b>bold</b> and <i>italic</i>")
    await app.send_message("me", "**bold** and _italic_", parse_mode=ParseMode.MARKDOWN)
    await app.send_message("me", "1 < 2 and **not bold**", parse_mode=None)

The accepted values are ``"markdown"`` (or ``"md"``), ``"html"`` and ``None``. A
``parse_mode`` passed to a method wins over the client default, and ``None`` sends
the text exactly as written. The same applies to captions in ``send_file()`` and
the other media methods, and to ``edit_message()``.

Markdown
--------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - You write
     - You get
   * - ``**text**`` or ``__text__``
     - bold
   * - ``*text*`` or ``_text_``
     - italic
   * - ``~~text~~``
     - strikethrough
   * - ``||text||`` or ``==text==``
     - spoiler
   * - text between single backticks
     - inline code
   * - lines between two lines of three backticks
     - code block, with a language after the first three
   * - ``> quoted line``
     - block quote
   * - ``[text](https://example.com)``
     - link
   * - ``[name](tg://user?id=123)``
     - mention of a user
   * - ``[text](mailto:a@b.c)`` and ``[text](tel:+1555)``
     - email and phone links
   * - ``![👍](tg://emoji?id=5368324170671202286)``
     - custom emoji

A code block looks like this:

.. code-block:: text

   ```python
   print("hello")
   ```

Markdown has no underline, because ``__text__`` is bold. Headings (``# Title``)
lose their marks and stay plain text. There is no escape character, so if the text
contains ``*`` or ``_`` that should stay, use HTML or ``parse_mode=None``.

HTML
----

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Tag
     - Result
   * - ``<b>``, ``<strong>``
     - bold
   * - ``<i>``, ``<em>``
     - italic
   * - ``<u>``, ``<ins>``
     - underline
   * - ``<s>``, ``<strike>``, ``<del>``
     - strikethrough
   * - ``<tg-spoiler>``, ``<mark>``
     - spoiler
   * - ``<code>``
     - inline code
   * - ``<pre language="python">``
     - code block with a language
   * - ``<blockquote>``
     - block quote
   * - ``<a href="https://example.com">``
     - link, and ``mailto:``, ``tel:`` and ``tg://user?id=123`` links
   * - ``<tg-emoji emoji-id="5368324170671202286">``
     - custom emoji
   * - ``<tg-time unix="1700000000" format="wDT">``
     - a date shown in the reader's time zone

Write ``&lt;``, ``&gt;`` and ``&amp;`` for the characters ``<``, ``>`` and ``&`` in
the text. Tags can be nested, for example ``<b><i>both</i></b>``.

Entities of received messages
-----------------------------

A message you receive has plain text in ``message.text`` and the formatting as a
list of entities in ``message.entities``. Each entity has a type, an ``offset`` and
a ``length`` counted in UTF-16 units, which is how Telegram counts, so a character
outside the Basic Multilingual Plane such as an emoji takes two.
