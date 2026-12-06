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
    hash: int
    device_model: str
    platform: str
    system_version: str
    api_id: int
    app_name: str
    date_created: int
    date_active: int
    ip: str
    country: str
    region: str
    current: bool
    raw: dict = field(default_factory=dict, repr=False)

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
    name: str
    about: str
    description: str
    commands: list[dict]
    raw: dict = field(default_factory=dict, repr=False)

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
    mute_until: int
    silent: bool
    show_previews: bool | None
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_tl(cls, d: dict) -> "NotifySettings":
        return cls(
            mute_until=_int(d, "mute_until"),
            silent=_bool(d, "silent"),
            show_previews=d.get("show_previews"),
            raw=d,
        )
