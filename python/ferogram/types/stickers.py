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

from dataclasses import dataclass, field

from ._util import _bool, _int, _str


@dataclass
class StickerSetInfo:
    """Basic details of a sticker set.

    Fields: `id`; `access_hash`; `title`; `short_name` (the name used in
    sticker set links); `count` (the number of stickers); `animated`;
    `videos`; `emojis` (True for custom emoji sets); and `raw`.
    """
    id: int
    access_hash: int
    title: str
    short_name: str
    count: int
    animated: bool
    videos: bool
    emojis: bool
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_tl(cls, d: dict) -> "StickerSetInfo":
        s = d.get("set", d)
        return cls(
            id=_int(s, "id"),
            access_hash=_int(s, "access_hash"),
            title=_str(s, "title"),
            short_name=_str(s, "short_name"),
            count=_int(s, "count"),
            animated=_bool(s, "animated"),
            videos=_bool(s, "videos"),
            emojis=_bool(s, "emojis"),
            raw=d,
        )
