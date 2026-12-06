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

from ._util import _bool, _int, _peer_to_id


@dataclass
class Dialog:
    peer: dict
    top_message: int
    unread_count: int
    unread_mentions_count: int
    unread_reactions_count: int
    pinned: bool
    folder_id: int | None
    community_id: int | None = None
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_tl(cls, d: dict) -> "Dialog":
        return cls(
            peer=d.get("peer") or {},
            top_message=_int(d, "top_message"),
            unread_count=_int(d, "unread_count"),
            unread_mentions_count=_int(d, "unread_mentions_count"),
            unread_reactions_count=_int(d, "unread_reactions_count"),
            pinned=_bool(d, "pinned"),
            folder_id=d.get("folder_id"),
            community_id=d.get("community_id"),
            raw=d,
        )

    @property
    def is_community(self) -> bool:
        return self.raw.get("_") == "dialogCommunity"

    @property
    def peer_id(self) -> int:
        pid = _peer_to_id(self.peer)
        if pid is not None:
            return pid
        if self.community_id:
            # No Peer::Community on the wire, so use the same
            # channel-style negative-id encoding as _peer_to_id does for
            # peerChannel, keeping ids from dialogCommunity consistent with
            # everything else (matches _resolve_int_peer's reverse mapping).
            return -(1_000_000_000 + self.community_id)
        return 0

    def __repr__(self) -> str:
        return f"Dialog(peer={self.peer}, unread={self.unread_count})"
