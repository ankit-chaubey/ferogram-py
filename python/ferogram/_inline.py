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

"""Inline result and inline message id conversion."""

from __future__ import annotations

import struct
from typing import Any

from ._internal import _markup_to_dict


def _web_document(url: str, mime_type: str, attributes: list | None = None) -> dict:
    return {"_": "inputWebDocument", "url": url, "size": 0, "mime_type": mime_type,
            "attributes": attributes or []}


def _inline_tuple_to_tl(r: tuple) -> dict:
    """Turn an inline result tuple into an inputBotInlineResult.

    Two layouts are accepted: the short ("article", id, title, description, text) and the
    12-field tuple that `InlineArticle`, `InlinePhoto` and `InlineDocument` produce:
    (kind, id, title, text, description, url, thumb_url, photo_url, width, height, mime, markup).

    Photo and document results are URL based: the media goes in `content` and is sent with
    `inputBotInlineMessageMediaAuto` (`text` becomes the caption). Articles send plain text.
    """
    kind = r[0] if r else "article"
    if kind not in ("article", "photo", "document"):
        raise ValueError(f"unknown inline result kind {kind!r}, expected article, photo or document")
    if len(r) == 5 and kind == "article":
        _, id_, title, desc, text = r
        url = thumb_url = photo_url = mime = reply_markup = None
        width = height = 0
    elif len(r) == 12:
        _, id_, title, text, desc, url, thumb_url, photo_url, width, height, mime, reply_markup = r
    else:
        raise ValueError(f"inline result tuple must have 5 or 12 items, got {len(r)}")

    if kind == "article":
        send_message: dict = {"_": "inputBotInlineMessageText", "message": text}
    else:
        send_message = {"_": "inputBotInlineMessageMediaAuto", "message": text}
    if reply_markup is not None:
        send_message["reply_markup"] = _markup_to_dict(reply_markup)

    result: dict = {
        "_": "inputBotInlineResult",
        "id": str(id_),
        "type": {"article": "article", "photo": "photo", "document": "file"}[kind],
        "title": title,
        "send_message": send_message,
    }
    if desc is not None:
        result["description"] = desc

    if kind == "article":
        if url is not None:
            result["url"] = url
    elif kind == "photo":
        sizes = ([{"_": "documentAttributeImageSize", "w": width, "h": height}]
                 if width and height else [])
        result["content"] = _web_document(photo_url, mime or "image/jpeg", sizes)
        thumb_url = thumb_url or photo_url
    else:
        result["content"] = _web_document(url, mime or "application/octet-stream")
    if thumb_url is not None:
        result["thumb"] = _web_document(thumb_url, "image/jpeg")
    return result


def _inline_message_id_to_tl(msg_id: Any) -> dict:
    """Build an InputBotInlineMessageID from whatever the caller has.

    Accepts the TL dict that inline updates deliver (used as is), an `InlineMessageId`,
    or a `(dc_id, id_bytes)` tuple. `id_bytes` is the decoded inline message id without
    its leading dc_id: 16 bytes (id:long, access_hash:long) for the old layout, or
    20 bytes (owner_id:long, id:int, access_hash:long) for the 64-bit layout.
    """
    if isinstance(msg_id, dict):
        if str(msg_id.get("_", "")).startswith("inputBotInlineMessageID"):
            return msg_id
        raise ValueError(f"not an inline message id: {msg_id.get('_')!r}")
    if hasattr(msg_id, "dc_id") and hasattr(msg_id, "id_bytes"):
        dc_id, raw = msg_id.dc_id, msg_id.id_bytes
    else:
        dc_id, raw = msg_id
    raw = bytes(raw)
    if len(raw) == 16:
        id_, access_hash = struct.unpack("<qq", raw)
        return {"_": "inputBotInlineMessageID", "dc_id": dc_id, "id": id_, "access_hash": access_hash}
    if len(raw) == 20:
        owner_id, id_, access_hash = struct.unpack("<qiq", raw)
        return {"_": "inputBotInlineMessageID64", "dc_id": dc_id, "owner_id": owner_id,
                "id": id_, "access_hash": access_hash}
    raise ValueError(f"inline message id bytes must be 16 or 20 long, got {len(raw)}")
