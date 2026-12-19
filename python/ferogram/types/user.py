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
    """
    id: int
    """User ID."""
    first_name: str
    """First name. Empty if there is none."""
    last_name: str
    """Last name. Empty if there is none."""
    username: str | None
    """Main username without the `@`, or None."""
    phone: str | None
    """Phone number, or None when it isn't visible to this account."""
    is_bot: bool
    """True if the user is a bot."""
    is_verified: bool
    """True if Telegram verified the account."""
    is_restricted: bool
    """True if the account is restricted."""
    is_scam: bool
    """True if the account is flagged as a scam."""
    is_fake: bool
    """True if the account is flagged as fake."""
    is_premium: bool
    """True if the user has Telegram Premium."""
    access_hash: int
    """Access hash Telegram needs for raw `Input*` peers. 0 if unknown."""
    lang_code: str
    """The user's language code. Empty if unknown."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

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
    """The extended profile of a user, as returned by `get_user_full()`."""
    id: int
    """User ID."""
    about: str
    """The user's bio."""
    common_chats_count: int
    """Number of chats you share with the user."""
    blocked: bool
    """True if you blocked the user."""
    phone_calls_available: bool
    """True if the user accepts phone calls."""
    video_calls_available: bool
    """True if the user accepts video calls."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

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
