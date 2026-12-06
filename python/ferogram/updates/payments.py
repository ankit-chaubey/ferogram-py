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

from ..types._util import _int, _str
from .base import Update


@dataclass
class ShippingAddress:
    street_line1: str
    street_line2: str
    city: str
    state: str
    country_iso2: str
    post_code: str

    @classmethod
    def from_tl(cls, d: dict) -> "ShippingAddress":
        return cls(
            _str(d, "street_line1"), _str(d, "street_line2"), _str(d, "city"),
            _str(d, "state"), _str(d, "country_iso2"), _str(d, "post_code"),
        )


@dataclass
class ShippingQuery(Update):
    query_id: int
    user_id: int
    payload: bytes
    shipping_address: ShippingAddress

    @classmethod
    def from_tl(cls, d: dict) -> "ShippingQuery":
        return cls(
            query_id=_int(d, "query_id"),
            user_id=_int(d, "user_id"),
            payload=d.get("payload") or b"",
            shipping_address=ShippingAddress.from_tl(d.get("shipping_address") or {}),
            raw=d,
        )

    async def get_sender(self) -> object:
        return await self._fetch_user(self.user_id)


@dataclass
class PreCheckoutQuery(Update):
    query_id: int
    user_id: int
    currency: str
    total_amount: int
    payload: bytes

    @classmethod
    def from_tl(cls, d: dict) -> "PreCheckoutQuery":
        return cls(
            query_id=_int(d, "query_id"),
            user_id=_int(d, "user_id"),
            currency=_str(d, "currency"),
            total_amount=_int(d, "total_amount"),
            payload=d.get("payload") or b"",
            raw=d,
        )

    async def get_sender(self) -> object:
        return await self._fetch_user(self.user_id)
