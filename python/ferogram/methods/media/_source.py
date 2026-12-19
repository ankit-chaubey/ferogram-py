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

"""Turning the `file` argument of the send methods into something Telegram accepts."""

from __future__ import annotations

import asyncio
import contextlib
import mimetypes
import os
import tempfile
from typing import Any, AsyncIterator
from urllib.parse import unquote, urlparse

from ...types import Document, Message, Photo

# Telegram shows these as photos. Everything else image-like is sent as a file.
PHOTO_MIMES = {"image/jpeg", "image/png"}

# inputMedia constructors that an album has to turn into a stored file first.
NEEDS_UPLOAD_MEDIA = {
    "inputMediaUploadedPhoto", "inputMediaUploadedDocument",
    "inputMediaPhotoExternal", "inputMediaDocumentExternal",
}

_DEFAULT_MIME = {
    "video": "video/mp4", "video_note": "video/mp4", "animation": "video/mp4",
    "audio": "audio/mpeg", "voice": "audio/ogg",
}


def is_url(file: Any) -> bool:
    return isinstance(file, str) and file.startswith(("http://", "https://"))


def sniff_mime(header: bytes, name: str | None = None) -> str:
    """Guess a MIME type from the first bytes of a file, then from its name."""
    if header[:4] == b"RIFF" and len(header) >= 12:
        riff = {b"WEBP": "image/webp", b"WAVE": "audio/wav", b"AVI ": "video/x-msvideo"}.get(header[8:12])
        if riff:
            return riff
    if header[4:8] == b"ftyp":
        brand = header[8:12]
        if brand in (b"M4A ", b"M4B "):
            return "audio/mp4"
        if brand == b"qt  ":
            return "video/quicktime"
        if brand in (b"heic", b"heix", b"mif1"):
            return "image/heic"
        return "video/mp4"
    sigs: list[tuple[bytes, str]] = [
        (b"\x89PNG",          "image/png"),
        (b"\xff\xd8\xff",     "image/jpeg"),
        (b"GIF8",             "image/gif"),
        (b"\x1aE\xdf\xa3",    "video/webm"),
        (b"OggS",             "audio/ogg"),
        (b"ID3",              "audio/mpeg"),
        (b"\xff\xfb",         "audio/mpeg"),
        (b"\xff\xf3",         "audio/mpeg"),
        (b"fLaC",             "audio/flac"),
        (b"%PDF",             "application/pdf"),
        (b"PK\x03\x04",       "application/zip"),
        (b"\x1f\x8b",         "application/gzip"),
        (b"BZh",              "application/x-bzip2"),
        (b"\xfd7zXZ",         "application/x-xz"),
        (b"7z\xbc\xaf'\x1c",  "application/x-7z-compressed"),
        (b"Rar!",             "application/x-rar-compressed"),
    ]
    for sig, mime in sigs:
        if header.startswith(sig):
            return mime
    guessed, _ = mimetypes.guess_type(name or "")
    return guessed or "application/octet-stream"


def url_mime(url: str) -> str:
    """The MIME type a URL most likely serves, judged by the extension in its path."""
    guessed, _ = mimetypes.guess_type(unquote(urlparse(url).path))
    return guessed or "application/octet-stream"


def pick_kind(mime: str, *, force_document: bool = False, voice_note: bool = False,
              video_note: bool = False, animation: bool = False) -> str:
    """Decide how a file is sent: photo, video, audio, voice, video_note, animation or document."""
    if force_document:
        return "document"
    if voice_note:
        return "voice"
    if video_note:
        return "video_note"
    if animation or mime == "image/gif":
        return "animation"
    if mime in PHOTO_MIMES:
        return "photo"
    if mime.startswith("video/"):
        return "video"
    if mime.startswith("audio/"):
        return "audio"
    return "document"


def fix_mime(kind: str, mime: str) -> str:
    """Replace a MIME type that does not fit how the file is sent, such as an
    unknown type on a file sent with `send_video()`."""
    want = _DEFAULT_MIME.get(kind)
    if want is None:
        return mime
    prefix = want.split("/")[0] + "/"
    if mime.startswith(prefix) or (kind == "animation" and mime == "image/gif"):
        return mime
    return want


def document_attributes(kind: str, name: str, mime: str = "", *, duration: float | None = None,
                        width: int | None = None, height: int | None = None,
                        audio: dict | None = None, extra: list | None = None) -> list[dict]:
    """The TL attributes of an uploaded document.

    `extra` attributes replace the generated ones of the same type, so you can
    pass your own `documentAttributeVideo` to set the real size.
    """
    attrs: dict[str, dict] = {"documentAttributeFilename": {"_": "documentAttributeFilename", "file_name": name}}
    if kind == "video" or (kind == "animation" and mime != "image/gif"):
        attrs["documentAttributeVideo"] = {
            "_": "documentAttributeVideo", "supports_streaming": True,
            "duration": float(duration or 0), "w": width or 1, "h": height or 1,
        }
    if kind == "animation":
        attrs["documentAttributeAnimated"] = {"_": "documentAttributeAnimated"}
    if kind == "video_note":
        attrs["documentAttributeVideo"] = {
            "_": "documentAttributeVideo", "round_message": True, "supports_streaming": True,
            "duration": float(duration or 0), "w": width or 240, "h": height or 240,
        }
    if kind == "voice":
        attrs["documentAttributeAudio"] = {"_": "documentAttributeAudio", "voice": True, "duration": int(duration or 0)}
    if kind == "audio" and audio:
        attrs["documentAttributeAudio"] = audio
    for attr in extra or []:
        attrs[attr["_"]] = attr
    return list(attrs.values())


@contextlib.asynccontextmanager
async def local_file(file: Any, file_name: str | None = None) -> AsyncIterator[tuple[str, str]]:
    """Yield `(path, name)` for a path, bytes or a binary file object.

    Bytes and file objects are written to a temporary file that is removed
    again when the block ends.
    """
    if isinstance(file, (str, os.PathLike)):
        path = os.fspath(file)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"No such file: {path!r}")
        yield path, file_name or os.path.basename(path)
        return
    if isinstance(file, (bytes, bytearray, memoryview)):
        data = bytes(file)
        name = file_name or "file"
    elif hasattr(file, "read"):
        data = await asyncio.to_thread(file.read)
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("file objects must be opened in binary mode")
        data = bytes(data)
        own = getattr(file, "name", None)
        name = file_name or (os.path.basename(own) if isinstance(own, str) else "file")
    else:
        raise TypeError(
            f"cannot send {type(file).__name__}: pass a path, URL, bytes, "
            "a binary file object, a Message, a Photo or a Document"
        )
    suffix = os.path.splitext(name)[1]
    if not suffix:
        suffix = mimetypes.guess_extension(sniff_mime(data[:64])) or ""
        name += suffix
    fd, path = tempfile.mkstemp(suffix=suffix)
    try:
        with os.fdopen(fd, "wb") as fh:
            await asyncio.to_thread(fh.write, data)
        yield path, name
    finally:
        with contextlib.suppress(OSError):
            os.unlink(path)


def media_object(file: Any) -> Photo | Document | None:
    """The `Photo` or `Document` behind a `Message`, `Photo` or `Document`, else None."""
    if isinstance(file, Message):
        if not isinstance(file.media, (Photo, Document)):
            raise ValueError("this message has no photo or file to send")
        return file.media
    return file if isinstance(file, (Photo, Document)) else None


def reference_media(obj: Photo | Document, spoiler: bool, ttl: int | None) -> dict:
    """An `inputMedia` that re-sends a file Telegram already has."""
    ref = {"id": obj.id, "access_hash": obj.access_hash, "file_reference": obj.file_reference}
    if isinstance(obj, Photo):
        media: dict = {"_": "inputMediaPhoto", "id": {"_": "inputPhoto", **ref}}
    else:
        media = {"_": "inputMediaDocument", "id": {"_": "inputDocument", **ref}}
    if spoiler:
        media["spoiler"] = True
    if ttl is not None:
        media["ttl_seconds"] = ttl
    return media


def uploaded_to_input(result: Any, original: dict) -> dict:
    """Turn the answer of `messages.uploadMedia` into an `inputMedia` that can go in an album."""
    kind = result.get("_") if isinstance(result, dict) else None
    if kind == "messageMediaPhoto" and isinstance(result.get("photo"), dict):
        obj = result["photo"]
        media: dict = {"_": "inputMediaPhoto", "id": {
            "_": "inputPhoto", "id": obj["id"], "access_hash": obj["access_hash"],
            "file_reference": obj.get("file_reference", b""),
        }}
    elif kind == "messageMediaDocument" and isinstance(result.get("document"), dict):
        obj = result["document"]
        media = {"_": "inputMediaDocument", "id": {
            "_": "inputDocument", "id": obj["id"], "access_hash": obj["access_hash"],
            "file_reference": obj.get("file_reference", b""),
        }}
    else:
        raise RuntimeError(f"Telegram did not accept the file for an album (got {kind})")
    if original.get("spoiler"):
        media["spoiler"] = True
    if original.get("ttl_seconds") is not None:
        media["ttl_seconds"] = original["ttl_seconds"]
    return media
