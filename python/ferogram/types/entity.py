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

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ._util import _int


@dataclass
class MessageEntity:
    """A formatted or special part of a message text, such as a mention, a link
    or a bold span.

    `offset` and `length` are in UTF-16 code units, the way Telegram counts
    them.

    Fields: `type` (a snake_case name such as `bold`, `url`, `text_url` or
    `mention_name`); `offset`; `length`; `url` (for text links); `user_id`
    (for mentions by ID); `language` (for code blocks); `custom_emoji_id`; and
    `raw`.
    """
    type: str
    offset: int
    length: int
    url: str | None = None
    user_id: int | None = None
    language: str | None = None
    custom_emoji_id: int | None = None
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_tl(cls, d: dict) -> "MessageEntity":
        name = (d.get("_") or "").removeprefix("messageEntity")
        return cls(
            type=re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower() or "unknown",
            offset=_int(d, "offset"),
            length=_int(d, "length"),
            url=d.get("url"),
            user_id=d.get("user_id"),
            language=d.get("language") or None,
            custom_emoji_id=d.get("document_id"),
            raw=d,
        )
