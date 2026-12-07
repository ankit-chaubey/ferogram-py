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

from ..._internal import _as_input_channel
from ..._wire import _rand_i64
from ...types import Peer


class PollMethods:
    async def send_poll(self, peer: Peer, question: str, answers: list[str], *,
                        quiz: bool = False, correct_index: int | None = None,
                        multiple_choice: bool = False, public_voters: bool = False,
                        shuffle_answers: bool = False, hide_results_until_close: bool = False,
                        close_period: int | None = None, close_date: int | None = None,
                        solution: str | None = None) -> None:
        input_peer = await self._resolve_peer(peer)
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
        await self._rpc({
            "_": "messages.sendMedia",
            "peer": input_peer,
            "media": media,
            "message": "",
            "random_id": _rand_i64(),
        })

    async def send_vote(self, peer: Peer, msg_id: int, options: list[bytes]) -> None:
        input_peer = await self._resolve_peer(peer)
        await self._rpc({"_": "messages.sendVote", "peer": input_peer, "msg_id": msg_id, "options": options})

    async def get_poll_votes(self, peer: Peer, msg_id: int, limit: int = 100) -> list[tuple[int, bytes]]:
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "messages.getPollVotes",
            "peer": input_peer,
            "id": msg_id,
            "limit": limit,
        })
        votes = result.get("votes", []) if isinstance(result, dict) else []
        return [(v.get("user_id", 0), v.get("option", b"")) for v in votes]

    async def get_poll_results(self, peer: Peer, msg_id: int, poll_hash: int = 0) -> dict:
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({"_": "messages.getPollResults", "peer": input_peer, "msg_id": msg_id,
                                  "poll_hash": poll_hash})
        return result if isinstance(result, dict) else {}

    async def poll_results(self, peer: Peer, msg_id: int) -> dict:
        return await self.get_poll_results(peer, msg_id)

    async def get_poll_stats(self, peer: Peer, msg_id: int) -> str:
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "stats.getMessagePublicForwards",
            "channel": _as_input_channel(input_peer, "get_poll_stats"),
            "msg_id": msg_id,
            "offset": "",
            "limit": 100,
        })
        return str(result)
