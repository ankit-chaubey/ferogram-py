# Copyright (c) Ankit Chaubey <ankitchaubey.dev@gmail.com>
# SPDX-License-Identifier: MIT OR Apache-2.0

"""ferogram.rich - Telegram rich message support.

Adds send_rich_message(), edit_rich_message(), send_rich_message_draft(),
and get_rich_message() to Client via _RichMixin.

The server parses the HTML or Markdown string into a RichBlock tree internally.
We pass the raw string inside inputRichMessageHTML / inputRichMessageMarkdown,
with an optional files= vector for pre-uploaded media.

Supported Markdown (mode="markdown"):
  **bold** __bold__  *italic* _italic_  ~~strike~~  `code`
  ||spoiler||  ==spoiler==  $math$  $$math$$
  # h1 through ###### h6
  - / * / + unordered list item
  1. ordered list item
  - [ ] task item   - [x] checked task item
  > blockquote (consecutive > lines merge into one block)
  --- divider
  | col | col |  table with :--- :---: ---: alignment
  [^id] footnote ref   [^id]: footnote definition
  [text](url)  [text](mailto:...)  [text](tel:...)  [text](tg://user?id=N)
  ![alt](tg://emoji?id=N)  ![alt](tg://time?unix=N&format=wDT)
  ![](https://url/photo.jpg "Caption")  media block
  ![](https://url/video.mp4)  ![](https://url/audio.mp3)
  ```lang\\ncode\\n```   ```math\\nformula\\n```
  <details open><summary>title</summary>content</details>
  <tg-collage>\\n![](url)\\n</tg-collage>
  <tg-slideshow>\\n![](url)\\n</tg-slideshow>
  <aside>pullquote<cite>author</cite></aside>
  <footer>footer text</footer>
  inline HTML: <u> <ins> <sub> <sup> <tg-spoiler> <tg-math> <tg-math-block>
               <tg-reference name="id"> <tg-time unix= format=>
               <tg-emoji emoji-id="N">  <img src="tg://emoji?id=N" alt="..."/>

Supported HTML (mode="html"):
  <b> <strong>  <i> <em>  <u> <ins>  <s> <strike> <del>
  <code>  <mark>  <sub>  <sup>  <tg-spoiler>
  <tg-math>formula</tg-math>  <tg-math-block>formula</tg-math-block>
  <a href="https://...">  <a href="mailto:">  <a href="tel:">
  <a href="tg://user?id=N">  <a href="#anchor">  <a name="anchor"></a>
  <tg-reference name="id">text</tg-reference>
  <tg-emoji emoji-id="N">alt</tg-emoji>
  <img src="tg://emoji?id=N" alt="..."/>
  <tg-time unix="N" format="wDT">fallback</tg-time>
  <h1>-<h6>  <p>  <pre>  <pre><code class="language-X">  <footer>
  <hr/>
  <ul><li>  <ol start="N" type="a" reversed><li value="N" type="i">
  <blockquote>text<cite>author</cite></blockquote>
  <aside>pullquote<cite>author</cite></aside>
  <img src="url"/>  <video src="url">  <audio src="url">
  <figure><img tg-spoiler/><figcaption>cap<cite>credit</cite></figcaption></figure>
  <tg-map lat="N" long="N" zoom="N"/>
  <tg-collage><img/><video/><figcaption>...</figcaption></tg-collage>
  <tg-slideshow><img/><video/><figcaption>...</figcaption></tg-slideshow>
  <table bordered striped>
    <caption>text</caption>
    <tr><th colspan="N" rowspan="N" align="left|center|right" valign="top|middle|bottom">
    <tr><td ...>
  </table>
  <details open><summary>title</summary>content</details>
  named entities: &amp; &lt; &gt; &quot; &apos; &nbsp; &hellip;
                  &mdash; &ndash; &lsquo; &rsquo; &ldquo; &rdquo;
  numeric entities: &#N;  &#xN;
"""

from .helpers import (
    _build_rich_files,
    _fetch_url,
    _guess_media_kind,
    _rich_html,
    _rich_markdown,
    _scan_media_urls_html,
    _scan_media_urls_markdown,
    _upload_url_as_rich_file,
)
from .mixin import _RichMixin

__all__ = [
    "_RichMixin",
    "_build_rich_files",
    "_fetch_url",
    "_guess_media_kind",
    "_rich_html",
    "_rich_markdown",
    "_scan_media_urls_html",
    "_scan_media_urls_markdown",
    "_upload_url_as_rich_file",
]
