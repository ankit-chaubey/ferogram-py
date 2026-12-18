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
    """A shipping address, as in `ShippingQuery.shipping_address`.

    Fields: `street_line1`, `street_line2`, `city`, `state`, `country_iso2`
    and `post_code`.
    """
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
    """A user entered a shipping address for an invoice with flexible prices.
    Delivered to `on_shipping_query()` handlers.

    Fields: `query_id`; `user_id`; `payload` (the bytes you set on the
    invoice); `shipping_address` (a `ShippingAddress`); and `raw`.
    """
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
        """Fetch the `User` who sent the query."""
        return await self._fetch_user(self.user_id)


@dataclass
class PreCheckoutQuery(Update):
    """A user is about to pay an invoice and Telegram is waiting for the bot to
    confirm. Delivered to `on_pre_checkout_query()` handlers.

    Fields: `query_id`; `user_id`; `currency`; `total_amount` (in the smallest
    unit of the currency); `payload` (the bytes you set on the invoice); and
    `raw`.
    """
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
        """Fetch the `User` who sent the query."""
        return await self._fetch_user(self.user_id)
