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

"""Polls and votes."""

from __future__ import annotations

from typing import Any

from ..._internal import _as_input_channel
from ..._wire import _rand_i64
from ...types import Message, Peer, PollResults


class PollMethods:
    """Polls and votes."""
    async def send_poll(self, peer: Peer, question: str, answers: list[str], *,
                        quiz: bool = False, correct_index: int | None = None,
                        multiple_choice: bool = False, public_voters: bool = False,
                        shuffle_answers: bool = False, hide_results_until_close: bool = False,
                        close_period: int | None = None, close_date: int | None = None,
                        solution: str | None = None, **options: Any) -> Message:
        """Send a poll and return the `Message`.

        `question` and `answers` are plain texts. For a quiz set `quiz=True` and pass the
        position of the right answer in `correct_index`, counting from 0. `solution` is
        the explanation shown after a quiz is answered. `multiple_choice` allows more
        than one answer, and is ignored for quizzes. `public_voters=True` makes the
        poll non-anonymous, `shuffle_answers` shuffles the answers for each user, and
        `hide_results_until_close` hides the results until the poll is closed.

        `close_period` is the number of seconds the poll stays open, and `close_date` is
        a Unix timestamp at which it closes. The other keyword arguments are those of
        `send_message()` that apply to media: `reply_to`, `reply_markup`, `silent`,
        `schedule_date`, `send_as` and so on.
        """
        poll: dict = {
            "_": "poll",
            "id": (_rand_i64() & 0x7FFFFFFFFFFFFFFF),
            "question": {"_": "textWithEntities", "text": question, "entities": []},
            "answers": [
                {"_": "pollAnswer",
                 "text": {"_": "textWithEntities", "text": a, "entities": []},
                 "option": bytes([i])}
                for i, a in enumerate(answers)
            ],
            "quiz": quiz,
            "multiple_choice": multiple_choice and not quiz,
            "public_voters": public_voters,
            "shuffle_answers": shuffle_answers,
            "hide_results_until_close": hide_results_until_close,
            "hash": 0,
        }
        if close_period is not None:
            poll["close_period"] = close_period
        if close_date is not None:
            poll["close_date"] = close_date
        media: dict = {"_": "inputMediaPoll", "poll": poll}
        if quiz and correct_index is not None:
            media["correct_answers"] = [correct_index]
        if solution:
            media["solution"] = solution
            media["solution_entities"] = []
        return await self._send_input_media(peer, media, **options)

    async def send_vote(self, peer: Peer, msg_id: int, options: list[bytes]) -> None:
        """Vote in a poll.

        `options` are the identifiers of the answers to vote for, as bytes. In polls
        created by `send_poll()` the identifier of an answer is its position as one
        byte, so the first answer is `b"\\x00"`.
        """
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.sendVote", "peer": input_peer, "msg_id": msg_id, "options": options})

    async def get_poll_votes(self, peer: Peer, msg_id: int, limit: int = 100) -> list[tuple[int, bytes]]:
        """Return who voted for what, up to `limit` entries.

        Each entry is a `(user_id, option)` tuple. Telegram only provides this for polls
        with public voters.
        """
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "messages.getPollVotes",
            "peer": input_peer,
            "id": msg_id,
            "limit": limit,
        })
        votes = result.get("votes", []) if isinstance(result, dict) else []
        return [(v.get("user_id", 0), v.get("option", b"")) for v in votes]

    async def get_poll_results(self, peer: Peer, msg_id: int, poll_hash: int = 0) -> PollResults | None:
        """Fetch the current results of a poll as `PollResults`.

        Returns None if Telegram's response has no poll results. `poll_hash` is passed
        to Telegram as is.
        """
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({"_": "messages.getPollResults", "peer": input_peer, "msg_id": msg_id,
                                  "poll_hash": poll_hash})
        return PollResults.from_tl(result) if isinstance(result, dict) else None

    async def get_poll_stats(self, peer: Peer, msg_id: int) -> str:
        """Return the public forwards of a channel message as a raw string.

        Despite its name, this does not return poll statistics. It calls
        `stats.getMessagePublicForwards` for the first 100 forwards, and `peer` must be
        a channel.
        """
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "stats.getMessagePublicForwards",
            "channel": _as_input_channel(input_peer, "get_poll_stats"),
            "msg_id": msg_id,
            "offset": "",
            "limit": 100,
        })
        return str(result)
