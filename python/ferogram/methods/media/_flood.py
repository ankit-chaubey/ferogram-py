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

import re

# Telegram answers bursts of getFile with FLOOD_WAIT_X / "FLOOD_WAIT (value: X)".
# X is the number of seconds to pause; the request is fine to repeat afterwards.
_FLOOD_WAIT_RE = re.compile(r"FLOOD(?:_PREMIUM)?_WAIT[^0-9]*(\d+)")
_MAX_FLOOD_SLEEP = 120   # seconds; longer waits are surfaced to the caller
_MAX_FLOOD_HITS = 50     # consecutive flood waits tolerated per worker


def _parse_flood_wait(msg: str) -> "int | None":
    m = _FLOOD_WAIT_RE.search(msg)
    return int(m.group(1)) if m else None
