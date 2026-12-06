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

from ...transfer import _resolve_quality_document


def _photo_size_bytes(size: dict) -> int:
    n = size.get("size")
    if isinstance(n, int):
        return n
    parts = size.get("sizes")
    if isinstance(parts, list) and parts:
        return max(parts)
    return 0


def media_location(media: dict, quality: str, home_dc: int) -> tuple[dict, int, int]:
    t = media.get("_", "")
    file_size = 0
    media_dc_id = home_dc

    if t == "messageMediaPhoto":
        photo = media.get("photo", {})
        sizes = photo.get("sizes", [])
        if not sizes:
            raise ValueError("Photo has no sizes")
        best = max(
            (s for s in sizes if isinstance(s, dict)),
            key=_photo_size_bytes,
            default=None,
        )
        if best is None:
            raise ValueError("Photo has no valid size entry")
        file_size = _photo_size_bytes(best)
        media_dc_id = photo.get("dc_id") or home_dc
        location = {
            "_": "inputPhotoFileLocation",
            "id": photo.get("id", 0),
            "access_hash": photo.get("access_hash", 0),
            "file_reference": photo.get("file_reference", b""),
            "thumb_size": best.get("type", "s"),
        }

    elif t == "messageMediaDocument":
        doc = _resolve_quality_document(media, quality)
        if not isinstance(doc, dict):
            raise ValueError("media has no downloadable document for the requested quality")
        file_size = doc.get("size", 0)
        media_dc_id = doc.get("dc_id") or home_dc
        location = {
            "_": "inputDocumentFileLocation",
            "id": doc.get("id", 0),
            "access_hash": doc.get("access_hash", 0),
            "file_reference": doc.get("file_reference", b""),
            "thumb_size": "",
        }

    else:
        raise ValueError(f"Unsupported media type: {t!r}")
    return location, file_size, media_dc_id
