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

from ...quality import (
    _resolve_quality_document,
    parse_quality,
    parse_thumb,
    photo_size_bytes,
    pick_photo_size,
    pick_thumb,
)


_photo_size_bytes = photo_size_bytes


def media_location(media: dict, quality: "str | int", home_dc: int,
                   thumb: "bool | str | None" = None) -> tuple[dict, int, int]:
    quality = parse_quality(quality)
    thumb = parse_thumb(thumb)
    t = media.get("_", "")
    file_size = 0
    media_dc_id = home_dc

    if t == "messageMediaPhoto":
        if thumb is not None:
            raise ValueError(
                "a photo has no separate thumbnail, pick a smaller size with quality=, "
                "see available_qualities()"
            )
        photo = media.get("photo", {})
        if not photo.get("sizes"):
            raise ValueError("Photo has no sizes")
        best = pick_photo_size(photo, quality)
        file_size = photo_size_bytes(best)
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
        thumb_size = ""
        if thumb is None:
            file_size = doc.get("size", 0)
        else:
            chosen = pick_thumb(doc, thumb)
            thumb_size = chosen.get("type", "")
            file_size = photo_size_bytes(chosen)
        media_dc_id = doc.get("dc_id") or home_dc
        location = {
            "_": "inputDocumentFileLocation",
            "id": doc.get("id", 0),
            "access_hash": doc.get("access_hash", 0),
            "file_reference": doc.get("file_reference", b""),
            "thumb_size": thumb_size,
        }

    else:
        raise ValueError(f"Unsupported media type: {t!r}")
    return location, file_size, media_dc_id
