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

from typing import Any


def _peer_to_id(peer: Any) -> int | None:
    if not isinstance(peer, dict):
        return None
    t = peer.get("_", "")
    if t == "peerUser" or "user_id" in peer:
        return peer.get("user_id") or None
    if t == "peerChannel" or "channel_id" in peer:
        cid = peer.get("channel_id")
        return -(1_000_000_000 + cid) if cid else None
    if t == "peerChat" or "chat_id" in peer:
        cid = peer.get("chat_id")
        return -cid if cid else None
    return None


def _int(d: dict, key: str, default: int = 0) -> int:
    return int(d.get(key) or default)


def _str(d: dict, key: str, default: str = "") -> str:
    return str(d.get(key) or default)


def _bool(d: dict, key: str) -> bool:
    return bool(d.get(key))
