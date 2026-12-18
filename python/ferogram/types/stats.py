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



@dataclass
class BroadcastStats:
    """Statistics of a channel, as returned by `get_broadcast_stats()`.

    Each field is the raw TL dict for one graph or figure: `period`,
    `followers`, `views_per_post`, `shares_per_post`, `reactions_per_post` and
    `enabled_notifications`. `raw` holds the whole response.
    """
    period: dict
    followers: dict
    views_per_post: dict
    shares_per_post: dict
    reactions_per_post: dict
    enabled_notifications: dict
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_tl(cls, d: dict) -> "BroadcastStats":
        return cls(
            period=d.get("period") or {},
            followers=d.get("followers") or {},
            views_per_post=d.get("views_per_post") or {},
            shares_per_post=d.get("shares_per_post") or {},
            reactions_per_post=d.get("reactions_per_post") or {},
            enabled_notifications=d.get("enabled_notifications") or {},
            raw=d,
        )


@dataclass
class MegagroupStats:
    """Statistics of a supergroup, as returned by `get_megagroup_stats()`.

    Each field is the raw TL dict for one graph or figure: `period`,
    `members`, `messages`, `viewers` and `posters`. `raw` holds the whole
    response.
    """
    period: dict
    members: dict
    messages: dict
    viewers: dict
    posters: dict
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_tl(cls, d: dict) -> "MegagroupStats":
        return cls(
            period=d.get("period") or {},
            members=d.get("members") or {},
            messages=d.get("messages") or {},
            viewers=d.get("viewers") or {},
            posters=d.get("posters") or {},
            raw=d,
        )
