# Copyright (c) Ankit Chaubey <ankitchaubey.dev@gmail.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
#
# ferogram is a high-performance Telegram MTProto framework written in Rust.
# ferogram-py is a Python MTProto library powered by ferogram, delivering
# native Rust performance through a clean and Pythonic API for building
# Telegram clients, bots, and applications.
#
# Rust: https://github.com/ankit-chaubey/ferogram
# Python: https://github.com/ankit-chaubey/ferogram-py
#
# If you use or modify this code, keep this notice at the top of the file
# and include the LICENSE-MIT or LICENSE-APACHE file from this repository.

"""Markdown to text and entities."""

from __future__ import annotations

import re

from .wire import _u16

_MARKDOWN_INLINE = re.compile(
    r'(?s)'
    r'(\x00PRE\x00([^\x00]*)\x00(.*?)(?=\n\x00|\Z))'
    r'|(\x00MATH\x00([^\n]*))'
    r'|(\x00QUOTE\x00([^\n]*))'
    r'|(\|\|(.+?)\|\|)'
    r'|(==(.+?)==)'
    r'|(\$\$(.+?)\$\$)'
    r'|(\$([^$\s][^$\n]*?)\$)'
    r'|(\*\*(.+?)\*\*)'
    r'|(__(.+?)__)'
    r'|(\*([^*\n]+?)\*)'
    r'|(_([^_\n]+?)_)'
    r'|(~~(.+?)~~)'
    r'|(```([a-zA-Z0-9]*)\n(.*?)```)'
    r'|(`([^`\n]+?)`)'
    r'|(\[(\^[^\]]+)\](?!\())'
    r'|(!?\[([^\]]*)\]\(([^)]+)\))'
)


def parse_markdown(text: str) -> tuple[str, list]:
    """Parse Telegram-style rich Markdown into (plain_text, MessageEntity list).

    Supported:
      **bold** / __bold__
      *italic* / _italic_
      ~~strikethrough~~
      `inline code`
      ||spoiler|| / ==spoiler==
      ```lang code block```
      [text](url)  links / mailto / tel / tg://user mention
      ![alt](tg://emoji?id=...)  custom emoji
      $math$  inline formula (code entity)
      > blockquote lines
      # Heading lines (kept as plain text)
      [^id] footnote refs (stripped)
    """
    entities: list = []
    plain_parts: list[str] = []

    # offset tracks the length of everything emitted to plain_parts so far,
    # updated in O(1) by _emit(). All appends to plain_parts must go through
    # _emit() so offset stays correct.
    offset = 0

    def cur_offset() -> int:
        return offset

    def _emit(s: str) -> None:
        nonlocal offset
        if s:
            plain_parts.append(s)
            offset += _u16(s)

    def push(fragment: str, etype: str, extra: dict | None = None) -> None:
        off = cur_offset()
        _emit(fragment)
        ent: dict = {"_": etype, "offset": off, "length": _u16(fragment)}
        if extra:
            ent.update(extra)
        entities.append(ent)

    # Pre-process block-level constructs line by line.
    lines = text.split("\n")
    processed: list[str] = []
    in_code = False
    code_lang = ""
    code_buf: list[str] = []

    for line in lines:
        if in_code:
            if line.strip().startswith("```"):
                processed.append("\x00PRE\x00" + code_lang + "\x00" + "\n".join(code_buf))
                in_code = False
                code_lang = ""
                code_buf = []
            else:
                code_buf.append(line)
            continue

        s = line.rstrip()
        if s.startswith("```"):
            in_code = True
            code_lang = s[3:].strip()
            code_buf = []
            continue

        # block math $$...$$ on its own line
        if (m_math := re.match(r'^\$\$(.+)\$\$$', s)):
            processed.append("\x00MATH\x00" + m_math.group(1))
            continue

        # blockquote
        if s.startswith(">"):
            processed.append("\x00QUOTE\x00" + s[1:].lstrip())
            continue

        # heading: strip markers, keep content
        m_h = re.match(r'^#{1,6}\s+(.*)', s)
        if m_h:
            processed.append(m_h.group(1))
            continue

        # horizontal rule
        if re.match(r'^[-*_]{3,}\s*$', s):
            continue

        # footnote definitions
        if re.match(r'^\[\^[^\]]+\]:', s):
            continue

        processed.append(line)

    if in_code and code_buf:
        processed.append("\x00PRE\x00" + code_lang + "\x00" + "\n".join(code_buf))

    src = "\n".join(processed)

    pos = 0
    for m in _MARKDOWN_INLINE.finditer(src):
        _emit(src[pos:m.start()])
        pos = m.end()
        g = m.groups()

        if g[0] is not None:
            push(g[2] or "", "messageEntityPre", {"language": g[1] or ""})
        elif g[3] is not None:
            push(g[4] or "", "messageEntityCode")
        elif g[5] is not None:
            content = g[6] or ""
            off = cur_offset()
            _emit(content)
            if content:
                entities.append({"_": "messageEntityBlockquote", "offset": off, "length": _u16(content)})
        elif g[7] is not None:
            push(g[8], "messageEntitySpoiler")
        elif g[9] is not None:
            push(g[10], "messageEntitySpoiler")
        elif g[11] is not None:
            push(g[12], "messageEntityCode")
        elif g[13] is not None:
            push(g[14], "messageEntityCode")
        elif g[15] is not None:
            push(g[16], "messageEntityBold")
        elif g[17] is not None:
            push(g[18], "messageEntityBold")
        elif g[19] is not None:
            push(g[20], "messageEntityItalic")
        elif g[21] is not None:
            push(g[22], "messageEntityItalic")
        elif g[23] is not None:
            push(g[24], "messageEntityStrike")
        elif g[25] is not None:
            push(g[27] or "", "messageEntityPre", {"language": g[26] or ""})
        elif g[28] is not None:
            push(g[29], "messageEntityCode")
        elif g[30] is not None:
            pass  # footnote ref stripped
        elif g[32] is not None:
            full_m = m.group(0)
            is_img = full_m.startswith("!")
            label = g[33] or ""
            url = (g[34] or "").strip()
            if is_img:
                me = re.match(r'tg://emoji\?id=(\d+)', url)
                if me:
                    push(label or "\U0001f44d", "messageEntityCustomEmoji",
                         {"document_id": int(me.group(1))})
                elif label:
                    _emit(label)
            else:
                if url.startswith("mailto:"):
                    push(label, "messageEntityEmail", {"url": url})
                elif url.startswith("tel:"):
                    push(label, "messageEntityPhone", {"url": url})
                elif (m_uid := re.match(r'tg://user\?id=(\d+)', url)):
                    uid = int(m_uid.group(1))
                    push(label, "messageEntityMentionName", {"user_id": uid})
                else:
                    push(label, "messageEntityTextUrl", {"url": url})

    _emit(src[pos:])
    plain = "".join(plain_parts)
    # strip any unmatched sentinels
    plain = re.sub(r'\x00[A-Z]+\x00[^\x00]*\x00?', '', plain)
    return plain, entities
