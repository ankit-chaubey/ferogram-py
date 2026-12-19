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
    """Basic details of a sticker set."""
    id: int
    """Sticker set ID."""
    access_hash: int
    """Access hash needed to use the set."""
    title: str
    """Title of the set."""
    short_name: str
    """The name used in sticker set links."""
    count: int
    """Number of stickers in the set."""
    animated: bool
    """True if the stickers are animated."""
    videos: bool
    """True if the stickers are videos."""
    emojis: bool
    """True for custom emoji sets."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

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
