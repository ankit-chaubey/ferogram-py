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

"""Picking a quality variant of a media file."""

from __future__ import annotations

import re


def _quality_candidates(media: dict) -> "list[dict]":
    """Every Document on `media` that could be a quality variant: the
    primary document (if any) followed by every entry in `alt_documents`
    (if any). Order is: primary first, then alternates in the order
    Telegram sent them - not sorted by resolution. Mirrors ferogram's Rust
    `quality_candidates`."""
    if not isinstance(media, dict) or media.get("_") != "messageMediaDocument":
        return []
    docs: "list[dict]" = []
    doc = media.get("document")
    if isinstance(doc, dict):
        docs.append(doc)
    for alt in media.get("alt_documents") or []:
        if isinstance(alt, dict):
            docs.append(alt)
    return docs


def _video_resolution(doc: dict) -> int:
    """Resolution (width * height) of a document, from its
    documentAttributeVideo if it has one. 0 for documents with no video
    attribute (audio, plain files) so they sort below anything with a
    real resolution."""
    for attr in doc.get("attributes", []) or []:
        if isinstance(attr, dict) and attr.get("_") == "documentAttributeVideo":
            return attr.get("w", 0) * attr.get("h", 0)
    return 0


def _video_height(doc: dict) -> int:
    """Height of a document's video attribute, 0 when it has none."""
    for attr in doc.get("attributes", []) or []:
        if isinstance(attr, dict) and attr.get("_") == "documentAttributeVideo":
            return attr.get("h", 0)
    return 0


_NAMED = ("original", "highest", "lowest")
_HEIGHT = re.compile(r"(\d{2,4})p")
_TYPE = re.compile(r"[a-z]{1,2}")

_QUALITY_HELP = (
    'use "original", "highest", "lowest", a video height such as 720 or "720p", '
    'or a photo size letter such as "m"'
)


def parse_quality(quality: "str | int") -> "str | int":
    """Validate `quality` and normalise it.

    Returns `"original"`, `"highest"` or `"lowest"`, an `int` video height
    (from `720` or `"720p"`), or a lowercase photo size type such as `"m"`.
    Raises `ValueError` for anything else.
    """
    if isinstance(quality, bool):
        raise ValueError(f"unknown quality {quality!r}, {_QUALITY_HELP}")
    if isinstance(quality, int):
        if quality > 0:
            return quality
    elif isinstance(quality, str):
        q = quality.strip().lower()
        if q in _NAMED:
            return q
        m = _HEIGHT.fullmatch(q)
        if m:
            return int(m.group(1))
        if _TYPE.fullmatch(q):
            return q
    raise ValueError(f"unknown quality {quality!r}, {_QUALITY_HELP}")


def parse_thumb(thumb: "bool | str | None") -> "str | None":
    """Validate `thumb`. Returns None (no thumbnail), `"highest"`, `"lowest"`
    or a thumbnail type letter. `True` means `"highest"`."""
    if thumb is None or thumb is False:
        return None
    if thumb is True:
        return "highest"
    if isinstance(thumb, str):
        t = thumb.strip().lower()
        if t in ("highest", "lowest") or _TYPE.fullmatch(t):
            return t
    raise ValueError(f'unknown thumb {thumb!r}, use True, "highest", "lowest" or a size letter such as "m"')


def _downloadable(size: object) -> bool:
    """True for a size Telegram serves through `upload.getFile`. Sizes that
    carry their bytes inside the message (stripped, cached) and vector path
    sizes cannot be fetched."""
    if not isinstance(size, dict) or "bytes" in size:
        return False
    return isinstance(size.get("size"), int) or bool(size.get("sizes"))


def photo_size_bytes(size: dict) -> int:
    """Byte size of a photo size entry. A progressive size reports its largest part."""
    n = size.get("size")
    if isinstance(n, int):
        return n
    parts = size.get("sizes")
    if isinstance(parts, list) and parts:
        return max(parts)
    return 0


def _size_info(size: dict) -> dict:
    return {
        "type": size.get("type", ""),
        "width": size.get("w", 0),
        "height": size.get("h", 0),
        "size": photo_size_bytes(size),
    }


def _sorted_sizes(sizes: "list | None") -> "list[dict]":
    out = [_size_info(s) for s in (sizes or []) if _downloadable(s)]
    out.sort(key=lambda s: (s["width"] * s["height"], s["size"]))
    return out


def available_qualities(media: dict) -> "list[dict]":
    """List the variants of `media` you can ask for with `quality=`, smallest first.

    `media` is the raw `messageMediaDocument` or `messageMediaPhoto` dict, for
    example `message.raw["media"]`.

    For a video, each entry is `{"width", "height", "size"}` and you pass its
    `height` as `quality`. For a photo, each entry is
    `{"type", "width", "height", "size"}` and you pass its `type`, for
    example `quality="m"`. The list is empty when there is only one version:
    plain files, audio, and videos Telegram did not transcode.
    """
    if isinstance(media, dict) and media.get("_") == "messageMediaPhoto":
        photo = media.get("photo")
        return _sorted_sizes(photo.get("sizes") if isinstance(photo, dict) else None)
    out: "list[dict]" = []
    for doc in _quality_candidates(media):
        for attr in doc.get("attributes", []) or []:
            if isinstance(attr, dict) and attr.get("_") == "documentAttributeVideo":
                out.append({
                    "width": attr.get("w", 0),
                    "height": attr.get("h", 0),
                    "size": doc.get("size", 0),
                })
                break
    out.sort(key=lambda q: q["width"] * q["height"])
    return out


def available_thumbs(media: dict) -> "list[dict]":
    """List the thumbnails of a document you can ask for with `thumb=`, smallest
    first, as `{"type", "width", "height", "size"}`. Pass `type` as `thumb`.

    Files, videos and audio can carry thumbnails. A photo has none of its own,
    its smaller sizes are listed by `available_qualities()`.
    """
    if not isinstance(media, dict) or media.get("_") != "messageMediaDocument":
        return []
    doc = media.get("document")
    return _sorted_sizes(doc.get("thumbs") if isinstance(doc, dict) else None)


def _resolve_quality_document(media: dict, quality: "str | int") -> "dict | None":
    """Resolve `quality` against the documents of `media` and return the chosen one.

    Falls back to the primary document whenever the requested quality does not
    exist for this media (no alternates, not a document, or `"original"`). A
    height picks the tallest variant that is not taller than it, or the
    smallest variant when every one is taller.
    """
    quality = parse_quality(quality)
    primary = None
    if isinstance(media, dict) and media.get("_") == "messageMediaDocument":
        doc = media.get("document")
        if isinstance(doc, dict):
            primary = doc

    chosen = None
    if isinstance(quality, int):
        videos = [(d, _video_height(d)) for d in _quality_candidates(media)]
        videos = [(d, h) for d, h in videos if h]
        if videos:
            fits = [(d, h) for d, h in videos if h <= quality]
            chosen = max(fits, key=lambda x: x[1])[0] if fits else min(videos, key=lambda x: x[1])[0]
    elif quality in ("highest", "lowest"):
        candidates = _quality_candidates(media)
        if candidates:
            pick = max if quality == "highest" else min
            chosen = pick(candidates, key=_video_resolution)
    elif quality != "original":
        raise ValueError(
            f'"{quality}" is a photo size and does not apply to videos or files, '
            'use "original", "highest", "lowest" or a height such as 720'
        )

    return chosen or primary


def pick_photo_size(photo: dict, quality: "str | int") -> dict:
    """Choose one downloadable size entry of a raw `photo` dict."""
    quality = parse_quality(quality)
    sizes = [s for s in photo.get("sizes", []) or [] if isinstance(s, dict)]
    usable = [s for s in sizes if _downloadable(s)]
    if not usable:
        raise ValueError("Photo has no downloadable size")
    if isinstance(quality, int):
        raise ValueError(
            'a height is for videos. For photos use "highest", "lowest" or a size letter '
            "such as \"m\", see available_qualities()"
        )
    if quality in ("original", "highest"):
        return max(usable, key=photo_size_bytes)
    if quality == "lowest":
        return min(usable, key=photo_size_bytes)
    for s in sizes:
        if s.get("type") == quality:
            if not _downloadable(s):
                raise ValueError(f"photo size {quality!r} is stored inside the message and cannot be downloaded")
            return s
    have = ", ".join(s["type"] for s in _sorted_sizes(sizes))
    raise ValueError(f"photo has no size {quality!r}, available: {have}")


def pick_thumb(document: dict, thumb: str) -> dict:
    """Choose one downloadable thumbnail of a raw `document` dict."""
    sizes = [s for s in document.get("thumbs", []) or [] if isinstance(s, dict)]
    usable = [s for s in sizes if _downloadable(s)]
    if not usable:
        raise ValueError("this file has no downloadable thumbnail")
    if thumb == "highest":
        return max(usable, key=photo_size_bytes)
    if thumb == "lowest":
        return min(usable, key=photo_size_bytes)
    for s in usable:
        if s.get("type") == thumb:
            return s
    have = ", ".join(s["type"] for s in _sorted_sizes(sizes))
    raise ValueError(f"no thumbnail {thumb!r}, available: {have}")
