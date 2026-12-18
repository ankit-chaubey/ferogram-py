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
class User:
    """A Telegram user or bot.

    Fields: `id`; `first_name`; `last_name`; `username`; `phone` (None unless
    Telegram shows it to you); `is_bot`, `is_verified`, `is_restricted`,
    `is_scam`, `is_fake` and `is_premium`; `access_hash`; `lang_code`; and
    `raw`.
    """
    id: int
    first_name: str
    last_name: str
    username: str | None
    phone: str | None
    is_bot: bool
    is_verified: bool
    is_restricted: bool
    is_scam: bool
    is_fake: bool
    is_premium: bool
    access_hash: int
    lang_code: str
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_tl(cls, d: dict) -> "User":
        return cls(
            id=_int(d, "id"),
            first_name=_str(d, "first_name"),
            last_name=_str(d, "last_name"),
            username=d.get("username") or (d.get("usernames") or [{}])[0].get("username"),
            phone=d.get("phone"),
            is_bot=_bool(d, "bot"),
            is_verified=_bool(d, "verified"),
            is_restricted=_bool(d, "restricted"),
            is_scam=_bool(d, "scam"),
            is_fake=_bool(d, "fake"),
            is_premium=_bool(d, "premium"),
            access_hash=_int(d, "access_hash"),
            lang_code=_str(d, "lang_code"),
            raw=d,
        )

    @property
    def full_name(self) -> str:
        """The first and last name joined with a space."""
        return f"{self.first_name} {self.last_name}".strip()

    def __repr__(self) -> str:
        return f"User(id={self.id}, name={self.full_name!r})"


@dataclass
class UserFull:
    """The extended profile of a user, as returned by `get_user_full()`.

    Fields: `id`; `about`; `common_chats_count`; `blocked`;
    `phone_calls_available`; `video_calls_available`; and `raw`.
    """
    id: int
    about: str
    common_chats_count: int
    blocked: bool
    phone_calls_available: bool
    video_calls_available: bool
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_tl(cls, d: dict) -> "UserFull":
        full = d.get("full_user", d)
        return cls(
            id=_int(full, "id"),
            about=_str(full, "about"),
            common_chats_count=_int(full, "common_chats_count"),
            blocked=_bool(full, "blocked"),
            phone_calls_available=_bool(full, "phone_calls_available"),
            video_calls_available=_bool(full, "video_calls_available"),
            raw=d,
        )
