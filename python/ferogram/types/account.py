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
class Authorization:
    """A logged-in session of the account, as listed by `get_authorizations()`."""
    hash: int
    """Identifier of the session."""
    device_model: str
    """Device model of the app that owns the session."""
    platform: str
    """Platform of the app."""
    system_version: str
    """Operating system version."""
    api_id: int
    """API ID of the app."""
    app_name: str
    """Name of the app."""
    date_created: int
    """When the session was created, as a Unix timestamp."""
    date_active: int
    """When the session was last used, as a Unix timestamp."""
    ip: str
    """IP address the session was last used from."""
    country: str
    """Country it was last used from."""
    region: str
    """Region it was last used from."""
    current: bool
    """True for the session that makes this request."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict) -> "Authorization":
        return cls(
            hash=_int(d, "hash"),
            device_model=_str(d, "device_model"),
            platform=_str(d, "platform"),
            system_version=_str(d, "system_version"),
            api_id=_int(d, "api_id"),
            app_name=_str(d, "app_name"),
            date_created=_int(d, "date_created"),
            date_active=_int(d, "date_active"),
            ip=_str(d, "ip"),
            country=_str(d, "country"),
            region=_str(d, "region"),
            current=_bool(d, "current"),
            raw=d,
        )

    def __repr__(self) -> str:
        return f"Authorization(device={self.device_model!r}, ip={self.ip!r})"


@dataclass
class BotInfo:
    """The profile texts of a bot, as returned by `get_bot_info()`."""
    name: str
    """Name of the bot."""
    about: str
    """The short bio."""
    description: str
    """Text shown in an empty chat with the bot."""
    commands: list[dict]
    """The bot's commands, as a list of command dicts."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict) -> "BotInfo":
        return cls(
            name=_str(d, "name"),
            about=_str(d, "about"),
            description=_str(d, "description"),
            commands=d.get("commands") or [],
            raw=d,
        )


@dataclass
class NotifySettings:
    """Notification settings for a peer, as returned by `get_notify_settings()`."""
    mute_until: int
    """Unix timestamp until which notifications are muted. 0 when not muted."""
    silent: bool
    """True if notifications arrive without sound."""
    show_previews: bool | None
    """Whether message previews are shown. None when the peer uses the account default."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict) -> "NotifySettings":
        return cls(
            mute_until=_int(d, "mute_until"),
            silent=_bool(d, "silent"),
            show_previews=d.get("show_previews"),
            raw=d,
        )
