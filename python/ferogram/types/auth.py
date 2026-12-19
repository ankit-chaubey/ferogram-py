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

from .enums import StrEnum


class SentCodeType(StrEnum):
    """How Telegram delivered a login code.

    Values: `APP`, `SMS`, `CALL`, `FLASH_CALL`, `MISSED_CALL`, `EMAIL`,
    `SETUP_EMAIL_REQUIRED`, `FRAGMENT_SMS`, `FIREBASE_SMS`, `SMS_WORD`,
    `SMS_PHRASE`, and `UNKNOWN` for types this library doesn't know.
    """
    APP = "app"
    SMS = "sms"
    CALL = "call"
    FLASH_CALL = "flash_call"
    MISSED_CALL = "missed_call"
    EMAIL = "email"
    SETUP_EMAIL_REQUIRED = "setup_email_required"
    FRAGMENT_SMS = "fragment_sms"
    FIREBASE_SMS = "firebase_sms"
    SMS_WORD = "sms_word"
    SMS_PHRASE = "sms_phrase"
    UNKNOWN = "unknown"


_KINDS = {
    "App": SentCodeType.APP, "Sms": SentCodeType.SMS, "Call": SentCodeType.CALL,
    "FlashCall": SentCodeType.FLASH_CALL, "MissedCall": SentCodeType.MISSED_CALL,
    "EmailCode": SentCodeType.EMAIL, "SetUpEmailRequired": SentCodeType.SETUP_EMAIL_REQUIRED,
    "FragmentSms": SentCodeType.FRAGMENT_SMS, "FirebaseSms": SentCodeType.FIREBASE_SMS,
    "SmsWord": SentCodeType.SMS_WORD, "SmsPhrase": SentCodeType.SMS_PHRASE,
}


def _kind(d: object) -> SentCodeType:
    name = (d.get("_", "") if isinstance(d, dict) else "").removeprefix("auth.sentCodeType")
    return _KINDS.get(name, SentCodeType.UNKNOWN)


@dataclass
class SentCode:
    """The result of asking Telegram to send a login code.

    Returned by `request_login_code()` and `resend_code()`, and passed to
    `sign_in()`.
    """
    phone_number: str
    """The phone number the code was sent to."""
    phone_code_hash: str
    """Hash to pass to `sign_in()` together with the code."""
    type: SentCodeType
    """How the code was delivered, as a `SentCodeType`."""
    next_type: SentCodeType | None
    """How a resend would be delivered, or None."""
    timeout: int | None
    """Seconds until a resend is allowed, or None."""
    authorized: bool
    """True when Telegram signed you in without needing a code."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict, phone: str = "") -> "SentCode":
        return cls(
            phone_number=d.get("phone_number") or phone,
            phone_code_hash=d.get("phone_code_hash") or "",
            type=_kind(d.get("type")),
            next_type=_kind(d["next_type"]) if d.get("next_type") else None,
            timeout=d.get("timeout"),
            authorized=d.get("_") == "auth.sentCodeSuccess",
            raw=d,
        )


@dataclass
class PasswordInfo:
    """Details of the two-step verification password, returned by `sign_in()`
    when the account has one.
    """
    hint: str
    """The hint set for the two-step verification password."""
    has_recovery: bool
    """True if a recovery email is set."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""

    @classmethod
    def from_tl(cls, d: dict) -> "PasswordInfo":
        return cls(hint=d.get("hint") or "", has_recovery=bool(d.get("has_recovery")), raw=d)
