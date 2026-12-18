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


@dataclass(kw_only=True)
class Photo:
    """A photo.

    Fields: `id`, `access_hash`, `file_reference` and `dc_id`, which identify
    the file on Telegram; `date` as a Unix timestamp; `width`, `height` and
    `size` of the largest available version; and `raw`.
    """
    id: int
    access_hash: int = 0
    file_reference: bytes = b""
    date: int = 0
    dc_id: int = 0
    width: int = 0
    height: int = 0
    size: int = 0
    raw: dict = field(default_factory=dict, repr=False)


@dataclass(kw_only=True)
class Document:
    """A file of any kind.

    `Video`, `Audio`, `Voice` and `Sticker` are subclasses with extra fields,
    and `Message.media` holds the most specific one.

    Fields: `id`, `access_hash`, `file_reference` and `dc_id`, which identify
    the file on Telegram; `date` as a Unix timestamp; `mime_type`; `size` in
    bytes; `file_name` (None when Telegram has none); and `raw`.
    """
    id: int
    access_hash: int = 0
    file_reference: bytes = b""
    date: int = 0
    dc_id: int = 0
    mime_type: str = ""
    size: int = 0
    file_name: str | None = None
    raw: dict = field(default_factory=dict, repr=False)


@dataclass(kw_only=True)
class Video(Document):
    """A video or a round video message.

    Has every field of `Document`, plus `duration` in seconds, `width`,
    `height`, `is_round` and `supports_streaming`.
    """
    duration: float = 0
    width: int = 0
    height: int = 0
    is_round: bool = False
    supports_streaming: bool = False


@dataclass(kw_only=True)
class Audio(Document):
    """A music or audio file.

    Has every field of `Document`, plus `duration` in seconds and `title` and
    `performer` (None when missing).
    """
    duration: int = 0
    title: str | None = None
    performer: str | None = None


@dataclass(kw_only=True)
class Voice(Document):
    """A voice message.

    Has every field of `Document`, plus `duration` in seconds and `waveform`
    (bytes, or None).
    """
    duration: int = 0
    waveform: bytes | None = None


@dataclass(kw_only=True)
class Sticker(Document):
    """A sticker.

    Has every field of `Document`, plus `emoji`, the emoji the sticker stands
    for.
    """
    emoji: str = ""


Media = Photo | Document


def _photo(d: dict) -> Photo:
    width = height = size = 0
    for s in d.get("sizes") or []:
        w, h = s.get("w") or 0, s.get("h") or 0
        if (w or h) and w * h >= width * height:
            width, height = w, h
            size = s.get("size") or max(s.get("sizes") or [0])
    return Photo(
        id=d.get("id") or 0, access_hash=d.get("access_hash") or 0,
        file_reference=d.get("file_reference") or b"", date=d.get("date") or 0,
        dc_id=d.get("dc_id") or 0, width=width, height=height, size=size, raw=d,
    )


def _document(d: dict) -> Document:
    attrs = {a.get("_"): a for a in d.get("attributes") or [] if isinstance(a, dict)}
    base = dict(
        id=d.get("id") or 0, access_hash=d.get("access_hash") or 0,
        file_reference=d.get("file_reference") or b"", date=d.get("date") or 0,
        dc_id=d.get("dc_id") or 0, mime_type=d.get("mime_type") or "",
        size=d.get("size") or 0,
        file_name=(attrs.get("documentAttributeFilename") or {}).get("file_name"),
        raw=d,
    )
    sticker = attrs.get("documentAttributeSticker")
    audio = attrs.get("documentAttributeAudio")
    video = attrs.get("documentAttributeVideo")
    if sticker:
        return Sticker(**base, emoji=sticker.get("alt") or "")
    if audio and audio.get("voice"):
        return Voice(**base, duration=audio.get("duration") or 0, waveform=audio.get("waveform"))
    if audio:
        return Audio(
            **base, duration=audio.get("duration") or 0,
            title=audio.get("title"), performer=audio.get("performer"),
        )
    if video:
        return Video(
            **base, duration=video.get("duration") or 0, width=video.get("w") or 0,
            height=video.get("h") or 0, is_round=bool(video.get("round_message")),
            supports_streaming=bool(video.get("supports_streaming")),
        )
    return Document(**base)


def parse_media(m: object) -> Media | None:
    """Turn the media of a raw message dict into a `Photo` or a `Document`
    subclass, or None when there is no supported media.
    """
    if not isinstance(m, dict):
        return None
    t = m.get("_")
    if t == "messageMediaPhoto":
        p = m.get("photo")
        if isinstance(p, dict) and p.get("_") != "photoEmpty":
            return _photo(p)
    elif t == "messageMediaDocument":
        d = m.get("document")
        if isinstance(d, dict) and d.get("_") != "documentEmpty":
            return _document(d)
    return None
