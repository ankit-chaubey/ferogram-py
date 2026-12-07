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


def available_qualities(media: dict) -> "list[dict]":
    """List every quality variant available for `media` (a raw
    messageMediaDocument dict), sorted ascending by resolution (primary
    document included if it has a video attribute). Empty for media with
    no video attributes at all - photos, audio, and documents Telegram
    didn't transcode into multiple qualities. Mirrors ferogram's Rust
    `available_qualities`.

    Each entry is `{"width": int, "height": int, "size": int}`. Use this
    to build your own quality picker, or just pass `"highest"`/`"lowest"`
    straight to `download_media` if you don't need the full list.
    """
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


def _resolve_quality_document(media: dict, quality: str) -> "dict | None":
    """Resolve `quality` ("original" | "highest" | "lowest") against
    `media`, returning the chosen document dict. Falls back to the
    primary document whenever the requested quality doesn't actually
    exist for this media (no alternates present, the media isn't a
    document at all, or "original" was requested outright). Mirrors
    ferogram's Rust `resolve_quality_document`."""
    primary = None
    if isinstance(media, dict) and media.get("_") == "messageMediaDocument":
        doc = media.get("document")
        if isinstance(doc, dict):
            primary = doc

    chosen = None
    if quality == "highest":
        candidates = _quality_candidates(media)
        if candidates:
            chosen = max(candidates, key=_video_resolution)
    elif quality == "lowest":
        candidates = _quality_candidates(media)
        if candidates:
            chosen = min(candidates, key=_video_resolution)

    return chosen or primary
