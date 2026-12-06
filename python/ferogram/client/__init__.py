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

from .main import Client
from .._internal import (
    _log,  # noqa: F401
    _ClientLoggerAdapter,  # noqa: F401
    _session_tag,  # noqa: F401
    SignInCodeInvalid,  # noqa: F401
    _Handler,  # noqa: F401
    _DEVICE_MODEL,  # noqa: F401
    _SYSTEM_VERSION,  # noqa: F401
    _APP_VERSION,  # noqa: F401
    _LANG_CODE,  # noqa: F401
    _SYSTEM_LANG,  # noqa: F401
    _LANG_PACK,  # noqa: F401
    _CID_INVOKE_WITH_LAYER,  # noqa: F401
    _CID_INIT_CONNECTION,  # noqa: F401
    _CID_HELP_GET_CONFIG,  # noqa: F401
    _CID_IMPORT_AUTHORIZATION,  # noqa: F401
    _pack_u32,  # noqa: F401
    _pack_i32,  # noqa: F401
    _pack_i64,  # noqa: F401
    _pack_str,  # noqa: F401
    _pack_bytes,  # noqa: F401
    _build_init_connection,  # noqa: F401
    _build_invoke_with_layer,  # noqa: F401
    _build_help_get_config,  # noqa: F401
    _build_import_authorization,  # noqa: F401
    _parse_proxy_link,  # noqa: F401
    StopPropagation,  # noqa: F401
    ContinuePropagation,  # noqa: F401
    _ALL_EVENTS,  # noqa: F401
    _markup_to_dict,  # noqa: F401
    _extract_invite_hash,  # noqa: F401
    _inline_tuple_to_tl,  # noqa: F401
    _srp_answer,  # noqa: F401
    _parse_migrate,  # noqa: F401
    _is_bot_token,  # noqa: F401
)
from ..transfer import (
    TransferHandle,  # noqa: F401
    TransferCancelled,  # noqa: F401
    TransferLimits,  # noqa: F401
    _quality_candidates,  # noqa: F401
    _video_resolution,  # noqa: F401
    available_qualities,  # noqa: F401
    _resolve_quality_document,  # noqa: F401
    _AUDIO_MIME,  # noqa: F401
    _VIDEO_MIME,  # noqa: F401
    _VOICE_MIME,  # noqa: F401
    _STICKER_MIME,  # noqa: F401
)

__all__ = ["Client", "StopPropagation", "ContinuePropagation", "TransferHandle", "TransferLimits", "TransferCancelled", "SignInCodeInvalid", "available_qualities"]
