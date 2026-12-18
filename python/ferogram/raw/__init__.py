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

"""Direct access to every method and type of Telegram's TL schema.

`LAYER` is the schema layer this build was generated from. Requests are in
`functions` and objects in `types`, both grouped by TL namespace, so
`messages.getHistory` is `raw.functions.messages.GetHistory`.

There are three ways to call them::

    from ferogram import raw

    # 1. client proxy: peers are resolved, simple arguments get defaults
    await app.raw.messages.GetHistory(peer="me", limit=10)

    # 2. typed objects: every required argument must be given
    await app.invoke(raw.functions.messages.GetHistory(
        peer=raw.types.InputPeerSelf(),
        offset_id=0, offset_date=0, add_offset=0,
        limit=10, max_id=0, min_id=0, hash=0,
    ))

    # 3. dicts, with the same required fields as the typed form
    await app.invoke({"_": "users.getUsers", "id": [{"_": "inputUserSelf"}]})

Results are dicts. See `Client.invoke`.
"""

from . import tl
_tl = tl
from .generated import functions, types
from .generated._tl_schema import LAYER

__all__ = ["functions", "types", "tl", "_tl", "LAYER"]
