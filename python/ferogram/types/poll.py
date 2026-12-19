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
class PollAnswer:
    """The result of one poll option."""
    option: bytes
    """Identifier bytes of the option, as in `PollVote.options`."""
    voters: int
    """Number of votes for the option."""
    chosen: bool
    """True if this account voted for it."""
    correct: bool
    """True for the right answer in a quiz."""


@dataclass
class PollResults:
    """The current results of a poll, as returned by `get_poll_results()`."""
    poll_id: int
    """ID of the poll."""
    total_voters: int
    """Total number of voters."""
    answers: list[PollAnswer]
    """The options with their vote counts, as `PollAnswer` objects."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict) -> "PollResults | None":
        for u in d.get("updates") or []:
            if isinstance(u, dict) and u.get("_") == "updateMessagePoll":
                res = u.get("results") or {}
                return cls(
                    poll_id=u.get("poll_id") or 0,
                    total_voters=res.get("total_voters") or 0,
                    answers=[
                        PollAnswer(r.get("option") or b"", r.get("voters") or 0,
                                   bool(r.get("chosen")), bool(r.get("correct")))
                        for r in res.get("results") or [] if isinstance(r, dict)
                    ],
                    raw=d,
                )
        return None
