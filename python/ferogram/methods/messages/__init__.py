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

"""Sending, editing, searching and reacting to messages, polls and drafts."""

from .history import MessageHistoryMethods
from .polls import PollMethods
from .send import MessageSendMethods
from .state import MessageStateMethods


class MessageMethods(MessageSendMethods, MessageHistoryMethods, MessageStateMethods, PollMethods):
    """Sending, editing, searching and reacting to messages, polls and drafts."""
