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
from typing import Any

GROUP_LIMIT = 1_000_000_000


def channel_chat_id(channel_id: int | None) -> int | None:
    """Convert a channel ID to the negative chat ID used by this library, or None
    when there is no channel.
    """
    return -(GROUP_LIMIT + channel_id) if channel_id else None


@dataclass(kw_only=True)
class Update:
    """Base class of the updates passed to handlers.

    Every update has `raw`, the original TL dict. Updates delivered to a
    handler are bound to the client, so helpers such as `get_sender()` and
    `answer()` work directly. An update built by hand has no client and raises
    `RuntimeError` when you call them.
    """
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""
    _client: Any = field(default=None, repr=False, compare=False)

    def _require_client(self) -> Any:
        if self._client is None:
            raise RuntimeError(
                f"This {type(self).__name__} isn't bound to a client. "
                "Methods only work on updates received from a dispatcher handler."
            )
        return self._client

    async def _fetch_user(self, user_id: int | None) -> Any:
        client = self._require_client()
        return None if user_id is None else await client.get_user(user_id)


@dataclass
class RawUpdate(Update):
    """An update that has no class of its own, delivered to `on_raw_update()`
    handlers.
    """
    type: str
    """The TL constructor name of the update."""

    @classmethod
    def from_tl(cls, d: dict) -> "RawUpdate":
        return cls(type=d.get("_", ""), raw=d)
