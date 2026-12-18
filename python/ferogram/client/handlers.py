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
    """Handler registration and the on_* decorators."""
    def _add_handler(self, event_type: str, func: Callable, filters: list, group: int) -> None:
        if group not in self._handlers[event_type]:
            self._handlers[event_type][group] = []
        self._handlers[event_type][group].append((func, filters))
        self._handler_groups_sorted.pop(event_type, None)

    def on_message(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for new messages. Use it as a decorator::

            @app.on_message(filters.private & filters.text)
            async def echo(client, message):
                await message.reply(message.text)

        The handler is called as `handler(client, message)` with a `Message` bound
        to the client. It can be a plain function or a coroutine.

        Every filter must pass for the handler to run. Combine filters with `&`,
        `|` and `~`, or pass several as separate arguments.

        Handlers are grouped by `group`, lowest first. In each group only the first
        handler whose filters pass runs, so put handlers in different groups when
        more than one should see the same message. Raise `StopPropagation` to skip
        all remaining groups, or `ContinuePropagation` to let the next handler in
        the same group run too.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("message", func, list(filters), group)
            return func
        return decorator

    def on_edited_message(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for edited messages.

        Works like `on_message()`; the handler gets the edited `Message`.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("edited_message", func, list(filters), group)
            return func
        return decorator

    def on_message_deleted(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for deleted messages. Use it as a decorator.

        The handler is called as `handler(client, update)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `update` is a `MessageDeletion` with `message_ids` and `chat_id`.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("message_deleted", func, list(filters), group)
            return func
        return decorator

    def on_callback_query(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for inline button presses. Use it as a decorator.

        The handler is called as `handler(client, query)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `query` is a `CallbackQuery`. Answer it with `answer_callback_query()`.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("callback_query", func, list(filters), group)
            return func
        return decorator

    def on_inline_query(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for inline queries (`@yourbot text`). Use it as a decorator.

        The handler is called as `handler(client, query)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `query` is an `InlineQuery`. Answer it with `answer_inline_query()`.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("inline_query", func, list(filters), group)
            return func
        return decorator

    def on_inline_send(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for inline results chosen by a user. Use it as a decorator.

        The handler is called as `handler(client, result)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("inline_send", func, list(filters), group)
            return func
        return decorator

    def on_user_status(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for user online and offline status changes. Use it as a decorator.

        The handler is called as `handler(client, update)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `update` is a `UserStatus`.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("user_status", func, list(filters), group)
            return func
        return decorator

    def on_chat_action(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for chat actions such as typing. Use it as a decorator.

        The handler is called as `handler(client, update)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `update` is a `ChatActionUpdate`.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("chat_action", func, list(filters), group)
            return func
        return decorator

    def on_participant_update(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for members joining, leaving or changing rights. Use it as a decorator.

        The handler is called as `handler(client, update)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `update` is a `ParticipantUpdate`.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("participant_update", func, list(filters), group)
            return func
        return decorator

    def on_join_request(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for requests to join a chat. Use it as a decorator.

        The handler is called as `handler(client, request)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `request` is a `JoinRequest`.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("join_request", func, list(filters), group)
            return func
        return decorator

    def on_message_reaction(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for reaction changes on messages. Use it as a decorator.

        The handler is called as `handler(client, update)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `update` is a `MessageReaction`.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("message_reaction", func, list(filters), group)
            return func
        return decorator

    def on_poll_vote(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for poll votes. Use it as a decorator.

        The handler is called as `handler(client, update)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `update` is a `PollVote`.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("poll_vote", func, list(filters), group)
            return func
        return decorator

    def on_bot_stopped(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for users blocking or unblocking the bot. Use it as a decorator.

        The handler is called as `handler(client, update)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `update` is a `BotStopped`.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("bot_stopped", func, list(filters), group)
            return func
        return decorator

    def on_shipping_query(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for invoice shipping queries. Use it as a decorator.

        The handler is called as `handler(client, query)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `query` is a `ShippingQuery`.
        """
        def decorator(fn: Callable) -> Callable:
            self._add_handler("shipping_query", fn, list(filters), group)
            return fn
        return decorator

    def on_pre_checkout_query(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for invoice pre-checkout queries. Use it as a decorator.

        The handler is called as `handler(client, query)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `query` is a `PreCheckoutQuery`.
        """
        def decorator(fn: Callable) -> Callable:
            self._add_handler("pre_checkout_query", fn, list(filters), group)
            return fn
        return decorator

    def on_chat_boost(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for chat boosts. Use it as a decorator.

        The handler is called as `handler(client, update)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `update` is a `ChatBoost`.
        """
        def decorator(fn: Callable) -> Callable:
            self._add_handler("chat_boost", fn, list(filters), group)
            return fn
        return decorator

    def on_raw_update(self, *filters: Callable, group: int = 0) -> Callable:
        """Register a handler for raw updates that no other handler type covers. Use it as a decorator.

        The handler is called as `handler(client, update)` and can be a plain
        function or a coroutine. See `on_message()` for how `filters` and `group`
        work.

        `update` is a `RawUpdate` wrapping the TL object.
        """
        def decorator(func: Callable) -> Callable:
            self._add_handler("raw_update", func, list(filters), group)
            return func
        return decorator

    def add_handler(self, event_type: str, func: Callable, *filters: Callable, group: int = 0) -> None:
        """Register a handler without the decorator.

        `event_type` is the name used internally, for example `"message"`,
        `"edited_message"` or `"callback_query"`. Raises `ValueError` for an unknown
        name. `filters` and `group` work as in `on_message()`.
        """
        if event_type not in self._handlers:
            raise ValueError(f"Unknown event type: {event_type!r}")
        self._add_handler(event_type, func, list(filters), group)

    def remove_handler(self, event_type: str, func: Callable, group: int = 0) -> bool:
        """Remove a handler added with `add_handler()` or an `on_*` decorator.

        Matches by function identity within `group`. Returns True if a handler was
        removed, False if none matched.
        """
        bucket = self._handlers.get(event_type, {}).get(group, [])
        for i, (f, _) in enumerate(bucket):
            if f is func:
                bucket.pop(i)
                return True
        return False
