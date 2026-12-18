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
from dataclasses import dataclass
from typing import Any

__all__ = [
    "InlineButton", "InlineKeyboard",
    "ReplyButton", "ReplyKeyboard",
    "RemoveKeyboard", "ForceReply",
]


@dataclass
class InlineButton:
    """A button shown under a message.

    Build buttons with the static constructors such as `callback()` or `url()`
    instead of calling the class directly, then put them in an `InlineKeyboard`.
    """
    text: str
    _kind: str
    _data: Any = None

    # constructors

    @staticmethod
    def callback(text: str, data: bytes | str) -> "InlineButton":
        """Button that sends `data` back to the bot as a callback query when tapped.

        `data` can be `str` or `bytes` and is limited to 64 bytes. A longer value
        raises `ValueError`.
        """
        raw = data.encode() if isinstance(data, str) else bytes(data)
        if len(raw) > 64:
            raise ValueError(f"callback data is limited to 64 bytes, got {len(raw)}")
        return InlineButton(text=text, _kind="callback", _data=raw)

    @staticmethod
    def url(text: str, url: str) -> "InlineButton":
        """Button that opens `url` when tapped."""
        return InlineButton(text=text, _kind="url", _data=url)

    @staticmethod
    def switch_inline(text: str, query: str) -> "InlineButton":
        """Button that starts inline mode in the current chat.

        The input field is filled with the bot's username followed by `query`.
        """
        return InlineButton(text=text, _kind="switch_inline", _data=query)

    @staticmethod
    def switch_elsewhere(text: str, query: str) -> "InlineButton":
        """Button that starts inline mode in a chat the user picks.

        Works like `switch_inline()`, but Telegram first asks the user which chat to use.
        """
        return InlineButton(text=text, _kind="switch_elsewhere", _data=query)

    @staticmethod
    def copy_text(text: str, copy_text: str) -> "InlineButton":
        """Button that copies `copy_text` to the clipboard when tapped."""
        return InlineButton(text=text, _kind="copy_text", _data=copy_text)

    @staticmethod
    def mini_app(text: str, url: str) -> "InlineButton":
        """Button that opens the mini app at `url` when tapped."""
        return InlineButton(text=text, _kind="mini_app", _data=url)

    @staticmethod
    def game(text: str) -> "InlineButton":
        """Button that launches the game attached to the message.

        Only valid on game messages.
        """
        return InlineButton(text=text, _kind="game")

    @staticmethod
    def buy(text: str) -> "InlineButton":
        """Button that pays the invoice attached to the message.

        Only valid on invoice messages.
        """
        return InlineButton(text=text, _kind="buy")

    def to_dict(self) -> dict:
        """Return the button in the TL dict form used in requests."""
        k = self._kind
        if k == "callback":
            kind = {"_": "inlineButtonTypeCallback", "data": self._data, "requires_password": False}
        elif k == "url":
            kind = {"_": "inlineButtonTypeUrl", "url": self._data}
        elif k == "switch_inline":
            kind = {"_": "inlineButtonTypeSwitchInline", "query": self._data, "same_peer": True}
        elif k == "switch_elsewhere":
            kind = {"_": "inlineButtonTypeSwitchInline", "query": self._data, "same_peer": False}
        elif k == "copy_text":
            kind = {"_": "inlineButtonTypeCopy", "copy_text": self._data}
        elif k == "mini_app":
            kind = {"_": "inlineButtonTypeWebView", "url": self._data}
        elif k == "game":
            kind = {"_": "inlineButtonTypeGame"}
        elif k == "buy":
            kind = {"_": "inlineButtonTypeBuy"}
        else:
            raise ValueError(f"unknown inline button kind: {k!r}")
        return {"_": "keyboardInlineButton", "text": self.text, "type": kind}

    def __repr__(self) -> str:
        return f"InlineButton({self.text!r}, kind={self._kind})"


class InlineKeyboard:
    """An inline keyboard that is attached to a message with `reply_markup`.

    Add rows with `add_row()`. A row holds at most 8 buttons and the whole
    keyboard at most 100.

        kb = InlineKeyboard()
        kb.add_row([InlineButton.callback("Yes", "yes"), InlineButton.callback("No", "no")])
        kb.add_row([InlineButton.url("Docs", "https://example.com")])
        await client.send_message(chat, "Continue?", reply_markup=kb)
    """
    def __init__(self) -> None:
        self._rows: list[list[InlineButton]] = []

    def add_row(self, buttons: list[InlineButton]) -> None:
        """Append a row of buttons.

        Raises `ValueError` if `buttons` is empty, has more than 8 buttons, or would
        take the keyboard past 100 buttons in total.
        """
        if not buttons:
            raise ValueError("row must contain at least one button")
        if len(buttons) > 8:
            raise ValueError(f"a row holds at most 8 buttons, got {len(buttons)}")
        if sum(len(r) for r in self._rows) + len(buttons) > 100:
            raise ValueError("an inline keyboard holds at most 100 buttons")
        self._rows.append(list(buttons))

    @property
    def row_count(self) -> int:
        """Number of rows added so far."""
        return len(self._rows)

    def to_dict(self) -> dict:
        """Return the keyboard in the TL dict form used in requests."""
        return {
            "_": "replyInlineMarkup",
            "rows": [
                {"_": "keyboardInlineButtonRow", "buttons": [b.to_dict() for b in row]}
                for row in self._rows
            ],
        }

    def __repr__(self) -> str:
        return f"InlineKeyboard(rows={len(self._rows)})"


@dataclass
class ReplyButton:
    """A button of a `ReplyKeyboard`.

    Build buttons with the static constructors such as `text()` or
    `request_phone()`.
    """
    text: str
    _kind: str = "text"
    _data: Any = None

    @staticmethod
    def text(label: str) -> "ReplyButton":
        """Plain button. Tapping it sends `label` as a normal message from the user."""
        return ReplyButton(text=label, _kind="text")

    @staticmethod
    def request_phone(label: str) -> "ReplyButton":
        """Button that asks the user to share their phone number."""
        return ReplyButton(text=label, _kind="request_phone")

    @staticmethod
    def request_geo(label: str) -> "ReplyButton":
        """Button that asks the user to share their current location."""
        return ReplyButton(text=label, _kind="request_geo")

    @staticmethod
    def request_poll(label: str) -> "ReplyButton":
        """Button that asks the user to create a poll and send it."""
        return ReplyButton(text=label, _kind="request_poll")

    @staticmethod
    def request_quiz(label: str) -> "ReplyButton":
        """Button that asks the user to create a quiz and send it."""
        return ReplyButton(text=label, _kind="request_quiz")

    @staticmethod
    def mini_app_simple(label: str, url: str) -> "ReplyButton":
        """Button that opens the mini app at `url`."""
        return ReplyButton(text=label, _kind="mini_app_simple", _data=url)

    def to_dict(self) -> dict:
        """Return the button in the TL dict form used in requests."""
        k = self._kind
        if k == "request_phone":
            kind = {"_": "buttonTypeRequestPhone"}
        elif k == "request_geo":
            kind = {"_": "buttonTypeRequestGeoLocation"}
        elif k in ("request_poll", "request_quiz"):
            kind = {"_": "buttonTypeRequestPoll", "quiz": k == "request_quiz"}
        elif k == "mini_app_simple":
            kind = {"_": "buttonTypeSimpleWebView", "url": self._data}
        else:
            kind = {"_": "buttonTypeDefault"}
        return {"_": "keyboardButton", "text": self.text, "type": kind}

    def __repr__(self) -> str:
        return f"ReplyButton({self.text!r})"


class ReplyKeyboard:
    """A custom keyboard that replaces the user's regular keyboard.

    `resize` shrinks the keyboard to fit its buttons. `single_use` hides it after
    one button is pressed. `selective` shows it only to the users mentioned in the
    message or to the author of the message being replied to. `placeholder` is the
    hint text shown in the input field while the keyboard is open.

    Add rows with `add_row()` and pass the keyboard as `reply_markup`.
    """
    def __init__(self, *, resize: bool = False, single_use: bool = False,
                 selective: bool = False, placeholder: str | None = None) -> None:
        self._rows: list[list[ReplyButton]] = []
        self.resize = resize
        self.single_use = single_use
        self.selective = selective
        self.placeholder = placeholder

    def add_row(self, buttons: list[ReplyButton]) -> None:
        """Append a row of buttons. Raises `ValueError` if `buttons` is empty."""
        if not buttons:
            raise ValueError("row must contain at least one button")
        self._rows.append(list(buttons))

    @property
    def row_count(self) -> int:
        """Number of rows added so far."""
        return len(self._rows)

    def to_dict(self) -> dict:
        """Return the keyboard in the TL dict form used in requests."""
        d: dict = {
            "_": "replyKeyboardMarkup",
            "resize": self.resize,
            "single_use": self.single_use,
            "selective": self.selective,
            "persistent": False,
            "rows": [
                {"_": "keyboardButtonRow", "buttons": [b.to_dict() for b in row]}
                for row in self._rows
            ],
        }
        if self.placeholder:
            d["placeholder"] = self.placeholder
        return d

    def __repr__(self) -> str:
        return f"ReplyKeyboard(rows={len(self._rows)}, resize={self.resize}, single_use={self.single_use})"


class RemoveKeyboard:
    """Markup that removes a custom `ReplyKeyboard`.

    With `selective=True` the keyboard is removed only for the users mentioned in
    the message or for the author of the message being replied to.
    """
    def __init__(self, selective: bool = False) -> None:
        self.selective = selective

    def to_dict(self) -> dict:
        """Return the markup in the TL dict form used in requests."""
        return {"_": "replyKeyboardHide", "selective": self.selective}

    def __repr__(self) -> str:
        return f"RemoveKeyboard(selective={self.selective})"


class ForceReply:
    """Markup that makes Telegram open the reply interface for the message, as if
    the user had tapped Reply.

    `single_use` and `selective` work as in `ReplyKeyboard`, and `placeholder` is
    the hint text shown in the input field.
    """
    def __init__(self, *, single_use: bool = False, selective: bool = False,
                 placeholder: str | None = None) -> None:
        self.single_use = single_use
        self.selective = selective
        self.placeholder = placeholder

    def to_dict(self) -> dict:
        """Return the markup in the TL dict form used in requests."""
        d: dict = {
            "_": "replyKeyboardForceReply",
            "single_use": self.single_use,
            "selective": self.selective,
        }
        if self.placeholder:
            d["placeholder"] = self.placeholder
        return d

    def __repr__(self) -> str:
        return f"ForceReply(single_use={self.single_use}, selective={self.selective})"
