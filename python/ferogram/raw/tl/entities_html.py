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

"""HTML to text and entities."""

from __future__ import annotations

import html as _html
import re

from .wire import _u16


def _html_unescape(s: str) -> str:
        return _html.unescape(s)


def _attr(tag_raw: str, name: str) -> str:
    """Extract an attribute value from a raw tag string."""
    m = re.search(rf'{re.escape(name)}=["\']([^"\']*)["\']', tag_raw)
    return m.group(1) if m else ""


_HTML_TAG_MAP: dict[str, str] = {
    "b": "messageEntityBold", "strong": "messageEntityBold",
    "i": "messageEntityItalic", "em": "messageEntityItalic",
    "u": "messageEntityUnderline", "ins": "messageEntityUnderline",
    "s": "messageEntityStrike", "strike": "messageEntityStrike", "del": "messageEntityStrike",
    "code": "messageEntityCode",
    "pre": "messageEntityPre",
    "mark": "messageEntitySpoiler",
    "tg-spoiler": "messageEntitySpoiler",
    "blockquote": "messageEntityBlockquote",
}


def parse_html(text: str) -> tuple[str, list]:
    """Parse HTML-formatted text into (plain_text, MessageEntity list).

    Supported tags:
      <b> <strong>                       bold
      <i> <em>                           italic
      <u> <ins>                          underline
      <s> <strike> <del>                 strikethrough
      <code>                             code (inline)
      <pre language="...">               pre block
      <mark>                             spoiler
      <tg-spoiler>                       spoiler
      <blockquote>                       blockquote
      <tg-emoji emoji-id="...">          custom emoji
      <img src="tg://emoji?id=..."/>     custom emoji (self-close form)
      <a href="...">                     text URL / mailto / tel / tg://user
      <tg-time unix="..." format="...">  formatted date
    """
    TAG_MAP = _HTML_TAG_MAP
    entities: list = []
    plain_parts: list[str] = []
    stack: list[tuple[str, int, dict]] = []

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

    i = 0
    src = text
    while i < len(src):
        if src[i] != "<":
            # Batch the whole run of plain text up to the next "<" (or end
            # of string) into a single append.
            next_lt = src.find("<", i)
            run_end = next_lt if next_lt != -1 else len(src)
            _emit(_html_unescape(src[i:run_end]))
            i = run_end
            continue
        end = src.find(">", i)
        if end == -1:
            _emit(src[i])
            i += 1
            continue
        tag_full = src[i + 1:end]
        i = end + 1

        self_close = tag_full.endswith("/")
        if self_close:
            tag_full = tag_full[:-1].rstrip()

        closing = tag_full.startswith("/")
        if closing:
            tag_name = tag_full[1:].split()[0].lower()
            attrs_raw = ""
        else:
            parts_split = tag_full.split(None, 1)
            tag_name = parts_split[0].lower()
            attrs_raw = parts_split[1] if len(parts_split) > 1 else ""

        if self_close:
            if not closing and tag_name == "img":
                src_val = _attr(attrs_raw, "src")
                m_eid = re.search(r'tg://emoji\?id=(\d+)', src_val)
                if m_eid:
                    off = cur_offset()
                    alt = _attr(attrs_raw, "alt")
                    char = alt or "\U0001f44d"
                    _emit(char)
                    entities.append({
                        "_": "messageEntityCustomEmoji",
                        "offset": off,
                        "length": _u16(char),
                        "document_id": int(m_eid.group(1)),
                    })
            continue

        if closing:
            for j in range(len(stack) - 1, -1, -1):
                etype, pstart, extra = stack[j]
                if extra.get("_tag") == tag_name:
                    length = cur_offset() - pstart
                    if length > 0 and etype != "__skip__":
                        ent: dict = {"_": etype, "offset": pstart, "length": length}
                        ent.update({k: v for k, v in extra.items() if k != "_tag"})
                        entities.append(ent)
                    stack.pop(j)
                    break
            continue

        # opening tags
        if tag_name == "a":
            href = _attr(attrs_raw, "href")
            if href.startswith("mailto:"):
                etype = "messageEntityEmail"
                extra_d: dict = {"_tag": "a", "url": href}
            elif href.startswith("tel:"):
                etype = "messageEntityPhone"
                extra_d = {"_tag": "a", "url": href}
            elif (m_uid := re.match(r'tg://user\?id=(\d+)', href)):
                uid = int(m_uid.group(1))
                etype = "messageEntityMentionName"
                extra_d = {"_tag": "a", "user_id": uid}
            elif href.startswith("#"):
                stack.append(("__skip__", cur_offset(), {"_tag": "a"}))
                continue
            else:
                etype = "messageEntityTextUrl"
                extra_d = {"_tag": "a", "url": href}
            stack.append((etype, cur_offset(), extra_d))

        elif tag_name == "tg-emoji":
            emoji_id_str = _attr(attrs_raw, "emoji-id")
            if emoji_id_str:
                stack.append(("messageEntityCustomEmoji", cur_offset(), {
                    "_tag": "tg-emoji",
                    "document_id": int(emoji_id_str),
                }))

        elif tag_name == "tg-time":
            unix_str = _attr(attrs_raw, "unix")
            fmt = _attr(attrs_raw, "format")
            if unix_str:
                stack.append(("messageEntityFormattedDate", cur_offset(), {
                    "_tag": "tg-time",
                    "date": int(unix_str),
                    "relative": "r" in fmt,
                    "short_time": "t" in fmt,
                    "long_time": "T" in fmt,
                    "short_date": "d" in fmt,
                    "long_date": "D" in fmt,
                    "day_of_week": "w" in fmt,
                }))

        elif tag_name == "tg-math":
            stack.append(("messageEntityCode", cur_offset(), {"_tag": "tg-math"}))

        elif tag_name == "pre":
            lang = _attr(attrs_raw, "language") or _attr(attrs_raw, "lang") or ""
            stack.append(("messageEntityPre", cur_offset(), {"_tag": "pre", "language": lang}))

        elif tag_name in TAG_MAP:
            etype = TAG_MAP[tag_name]
            stack.append((etype, cur_offset(), {"_tag": tag_name}))
        # ignore unknown/block tags (h1-h6, p, div, br, aside, details, tg-collage, etc.)

    # flush unclosed frames
    for etype, pstart, extra in stack:
        length = cur_offset() - pstart
        if length > 0 and etype not in ("__skip__",):
            ent = {"_": etype, "offset": pstart, "length": length}
            ent.update({k: v for k, v in extra.items() if k != "_tag"})
            entities.append(ent)

    return "".join(plain_parts), entities
