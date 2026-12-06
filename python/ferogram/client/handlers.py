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

"""Handler registration and the on_* decorators."""

from __future__ import annotations

from typing import Callable



class HandlerMixin:
    def _add_handler(self, event_type: str, func: Callable, filters: list, group: int) -> None:
        if group not in self._handlers[event_type]:
            self._handlers[event_type][group] = []
        self._handlers[event_type][group].append((func, filters))
        self._handler_groups_sorted.pop(event_type, None)

    def on_message(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("message", func, list(filters), group)
            return func
        return decorator

    def on_edited_message(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("edited_message", func, list(filters), group)
            return func
        return decorator

    def on_message_deleted(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("message_deleted", func, list(filters), group)
            return func
        return decorator

    def on_callback_query(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("callback_query", func, list(filters), group)
            return func
        return decorator

    def on_inline_query(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("inline_query", func, list(filters), group)
            return func
        return decorator

    def on_inline_send(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("inline_send", func, list(filters), group)
            return func
        return decorator

    def on_user_status(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("user_status", func, list(filters), group)
            return func
        return decorator

    def on_chat_action(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("chat_action", func, list(filters), group)
            return func
        return decorator

    def on_participant_update(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("participant_update", func, list(filters), group)
            return func
        return decorator

    def on_join_request(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("join_request", func, list(filters), group)
            return func
        return decorator

    def on_message_reaction(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("message_reaction", func, list(filters), group)
            return func
        return decorator

    def on_poll_vote(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("poll_vote", func, list(filters), group)
            return func
        return decorator

    def on_bot_stopped(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("bot_stopped", func, list(filters), group)
            return func
        return decorator

    def on_shipping_query(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(fn: Callable) -> Callable:
            self._add_handler("shipping_query", fn, list(filters), group)
            return fn
        return decorator

    def on_pre_checkout_query(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(fn: Callable) -> Callable:
            self._add_handler("pre_checkout_query", fn, list(filters), group)
            return fn
        return decorator

    def on_chat_boost(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(fn: Callable) -> Callable:
            self._add_handler("chat_boost", fn, list(filters), group)
            return fn
        return decorator

    def on_raw_update(self, *filters: Callable, group: int = 0) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._add_handler("raw_update", func, list(filters), group)
            return func
        return decorator

    def add_handler(self, event_type: str, func: Callable, *filters: Callable, group: int = 0) -> None:
        if event_type not in self._handlers:
            raise ValueError(f"Unknown event type: {event_type!r}")
        self._add_handler(event_type, func, list(filters), group)

    def remove_handler(self, event_type: str, func: Callable, group: int = 0) -> bool:
        bucket = self._handlers.get(event_type, {}).get(group, [])
        for i, (f, _) in enumerate(bucket):
            if f is func:
                bucket.pop(i)
                return True
        return False
