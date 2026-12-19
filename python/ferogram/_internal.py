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

"""Shared constants and helpers used by `Client` and its method groups."""

from __future__ import annotations

import base64
import logging
import re
from typing import Any

from ._ferogram import srp_calculate

_log = logging.getLogger("ferogram")


class _ClientLoggerAdapter(logging.LoggerAdapter):
    """Prefixes every record with a short tag identifying which `Client`
    instance logged it, so output from two clients running in the same
    process (e.g. a userbot + a bot account) doesn't collapse into one
    indistinguishable stream. The tag starts as the session name/type and
    gains a "dcN" suffix once start() knows which DC it landed on.
    """

    def process(self, msg, kwargs):
        return f"[{self.extra['client']}] {msg}", kwargs


def _session_tag(session: Any, session_string: str | None) -> str:
    """Short, stable identifier for a session, used to tag log lines.

    Doesn't try to be unique - just distinguishable enough to tell two
    Client instances' log lines apart at a glance.
    """
    if session_string:
        return "session_string"
    if isinstance(session, str):
        return session
    return type(session).__name__


class SignInCodeInvalid(RuntimeError):
    """Raised by sign_in() when Telegram rejects the login code.

    `expired` is True for PHONE_CODE_EXPIRED (the code timed out - call
    resend_code() before trying again) and False for PHONE_CODE_INVALID /
    PHONE_CODE_EMPTY (the code itself was wrong - just re-prompt and retry
    with the same sent_code). Mirrors ferogram's Rust `SignInError::InvalidCode`.
    """
    def __init__(self, message: str, expired: bool = False) -> None:
        super().__init__(message)
        self.expired = expired


def _parse_proxy_link(url: str) -> dict:
    """Parse a `https://t.me/proxy?...` or `tg://proxy?...` MTProxy link into
    `{"dc_addr": ..., "transport": ..., "proxy_secret": ..., "domain": ...}`,
    mirroring ferogram's Rust `parse_proxy_link`. `domain` is only
    meaningful (non-None) for "faketls" links - the SNI hostname presented
    in the fake TLS ClientHello, taken from the secret's trailing bytes if
    present, else falling back to the link's own `server` host.
    """
    for prefix in ("https://t.me/proxy?", "tg://proxy?"):
        if url.startswith(prefix):
            rest = url[len(prefix):]
            break
    else:
        raise ValueError(f"not an MTProxy link: {url!r}")

    params = dict(kv.split("=", 1) for kv in rest.split("&") if "=" in kv)
    try:
        host = params["server"]
        port = int(params["port"])
        secret_param = params["secret"]
    except (KeyError, ValueError) as exc:
        raise ValueError(f"invalid MTProxy link {url!r}: missing/bad server, port, or secret") from exc

    if len(secret_param) >= 32 and all(c in "0123456789abcdefABCDEF" for c in secret_param):
        secret_bytes = bytes.fromhex(secret_param)
    else:
        padded = secret_param.replace("-", "+").replace("_", "/")
        pad_len = (-len(padded)) % 4
        secret_bytes = base64.b64decode(padded + "=" * pad_len)

    if not secret_bytes:
        raise ValueError(f"invalid MTProxy link {url!r}: empty secret")

    prefix_byte = secret_bytes[0]
    domain = None
    if prefix_byte == 0xDD:
        key = secret_bytes[1:17]
        transport = "padded_intermediate"
    elif prefix_byte == 0xEE:
        key = secret_bytes[1:17]
        domain = secret_bytes[17:].decode("utf-8", errors="replace") if len(secret_bytes) > 17 else host
        transport = "faketls"
    else:
        key = secret_bytes[:16]
        transport = "obfuscated"

    return {
        "dc_addr": f"{host}:{port}",
        "transport": transport,
        "proxy_secret": key.hex(),
        "domain": domain,
    }


class StopPropagation(Exception):
    """Raise inside a handler to stop processing all further handlers for this update."""


class ContinuePropagation(Exception):
    """Raise inside a handler to skip to the next matching handler in the same group."""


_ALL_EVENTS = (
    "message",
    "edited_message",
    "message_deleted",
    "callback_query",
    "inline_query",
    "inline_send",
    "user_status",
    "chat_action",
    "participant_update",
    "join_request",
    "message_reaction",
    "poll_vote",
    "bot_stopped",
    "raw_update",
    "shipping_query",
    "pre_checkout_query",
    "chat_boost",
)


def _reply_to_dict(reply_to: Any) -> dict:
    """The `InputReplyTo` for a message ID, a `Message` or a ready TL dict."""
    if isinstance(reply_to, dict):
        return reply_to
    return {"_": "inputReplyToMessage", "reply_to_msg_id": getattr(reply_to, "id", reply_to)}


def _markup_to_dict(markup: Any) -> dict:
    if isinstance(markup, dict):
        return markup
    if hasattr(markup, "to_dict"):
        return markup.to_dict()
    return {}


def _extract_invite_hash(link: str) -> str:
    if "+" in link:
        return link.split("+")[-1]
    if "/" in link:
        return link.rstrip("/").split("/")[-1]
    return link


def _srp_answer(pw_info: dict, password: str) -> dict:
    if not pw_info.get("has_password"):
        return {"_": "inputCheckPasswordEmpty"}

    algo = pw_info.get("current_algo") or {}
    if algo.get("_") != "passwordKdfAlgoSHA256SHA256PBKDF2HMACSHA512iter100000SHA256ModPow":
        raise RuntimeError(f"unsupported password KDF algo: {algo.get('_')}")

    salt1 = algo.get("salt1", b"")
    salt2 = algo.get("salt2", b"")
    g     = algo.get("g", 0)
    p     = algo.get("p", b"")
    srp_b = pw_info.get("srp_B", b"")
    srp_id = pw_info.get("srp_id", 0)

    g_a, m1 = srp_calculate(salt1, salt2, p, g, srp_b, password)

    return {
        "_": "inputCheckPasswordSRP",
        "srp_id": srp_id,
        "A": bytes(g_a),
        "M1": bytes(m1),
    }


def _parse_migrate(err: str) -> int | None:
    m = re.search(r'MIGRATE[^(]*\((?:value: )?(\d+)\)', err)
    if m:
        return int(m.group(1))
    return None


def _is_bot_token(s: str) -> bool:
    """Bot tokens look like '123456789:AAAbcdEf...'; phone numbers don't contain ':'."""
    return bool(re.match(r'^\d+:[A-Za-z0-9_-]+$', s))


def _as_input_channel(input_peer: dict, what: str) -> dict:
    """Turn a resolved `inputPeerChannel` into the `inputChannel` that channels.* and stats.*
    requests expect. Serializing the peer constructor in an InputChannel field would put the
    wrong constructor id on the wire."""
    if input_peer.get("_") != "inputPeerChannel":
        raise ValueError(f"{what}: peer must be a channel or supergroup")
    return {
        "_": "inputChannel",
        "channel_id": input_peer["channel_id"],
        "access_hash": input_peer.get("access_hash", 0),
    }
