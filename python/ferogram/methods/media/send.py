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

"""Sending media messages."""

from __future__ import annotations

import asyncio
import mimetypes
import os

from ..._wire import _rand_i64
from ...transfer import (
    _AUDIO_MIME,
    _STICKER_MIME,
    _VIDEO_MIME,
    _VOICE_MIME,
)
from ...types import Message, ParseMode, Peer
from .meta import audio_attr


class SendMediaMethods:
    """Sending photos, documents, audio, video, voice messages and stickers."""
    async def send_photo(self, peer: Peer, path: str, caption: str = "", *,
                         parse_mode: ParseMode | str | None = None,
                         reply_to: int | None = None) -> Message:
        """Send a local image as a photo and return the `Message`.

        `path` must be an existing file, otherwise `FileNotFoundError` is raised.
        `caption` is parsed with `parse_mode` like message text. `reply_to` is the
        ID of the message to quote. To keep the original file without Telegram's
        compression use `send_document()`.
        """
        if not os.path.isfile(path):
            raise FileNotFoundError(f"No such file: {path!r}")
        plain_cap, cap_entities = self._parse_text(caption, parse_mode)
        input_peer = await self._resolve_peer(peer)
        file_input = await self.upload_file(path)
        req: dict = {
            "_": "messages.sendMedia",
            "peer": input_peer,
            "media": {"_": "inputMediaUploadedPhoto", "file": file_input},
            "message": plain_cap,
            "random_id": _rand_i64(),
        }
        if cap_entities:
            req["entities"] = cap_entities
        if reply_to is not None:
            req["reply_to"] = {"_": "inputReplyToMessage", "reply_to_msg_id": reply_to}
        resp = await self._rpc(req)
        return self._extract_sent_message(resp, text=plain_cap, peer_id=input_peer)

    async def send_file(self, peer: Peer, path: str, caption: str = "", mime_type: str | None = None, *,
                        parse_mode: ParseMode | str | None = None) -> Message:
        """Send a local file as a document. Same as `send_document()` without
        `reply_to`, `attributes` and `thumb`.
        """
        return await self.send_document(peer, path, caption, mime_type, parse_mode=parse_mode)

    async def send_document(self, peer: Peer, path: str, caption: str = "", mime_type: str | None = None, *,
                             parse_mode: ParseMode | str | None = None,
                             reply_to: int | None = None,
                             attributes: list | None = None,
                             thumb: str | None = None) -> Message:
        """Send a local file as a document and return the `Message`.

        `mime_type` defaults to `application/octet-stream`. `attributes` is an
        optional list of TL document attributes and `thumb` a path to a thumbnail
        image. `caption`, `parse_mode` and `reply_to` work as in `send_photo()`.
        """
        if not os.path.isfile(path):
            raise FileNotFoundError(f"No such file: {path!r}")
        plain_cap, cap_entities = self._parse_text(caption, parse_mode)
        input_peer = await self._resolve_peer(peer)
        file_input = await self.upload_file(path)
        if mime_type is None:
            mime_type = "application/octet-stream"
        media: dict = {
            "_": "inputMediaUploadedDocument",
            "file": file_input,
            "mime_type": mime_type,
            "attributes": [
                {"_": "documentAttributeFilename", "file_name": os.path.basename(path)},
                *(attributes or []),
            ],
        }
        if thumb is not None:
            media["thumb"] = await self.upload_file(thumb)
        req: dict = {
            "_": "messages.sendMedia",
            "peer": input_peer,
            "media": media,
            "message": plain_cap,
            "random_id": _rand_i64(),
        }
        if cap_entities:
            req["entities"] = cap_entities
        if reply_to is not None:
            req["reply_to"] = {"_": "inputReplyToMessage", "reply_to_msg_id": reply_to}
        resp = await self._rpc(req)
        return self._extract_sent_message(resp, text=plain_cap, peer_id=input_peer)

    async def send_audio(self, peer: Peer, path: str, caption: str = "", *,
                         title: str | None = None, performer: str | None = None,
                         duration: int | None = None, thumb: str | None = None) -> Message:
        """Send an audio file as a music track and return the `Message`.

        `title`, `performer` and `duration` (seconds) are filled in from the file's
        tags when you leave them out and the optional `mutagen` package is
        installed. `thumb` is a path to a cover image.
        """
        if not os.path.isfile(path):
            raise FileNotFoundError(f"No such file: {path!r}")
        attr = await asyncio.to_thread(audio_attr, path, title, performer, duration)
        return await self.send_document(
            peer, path, caption, _AUDIO_MIME,
            attributes=[attr] if attr else None, thumb=thumb,
        )

    async def send_video(self, peer: Peer, path: str, caption: str = "") -> Message:
        """Send a local video file and return the `Message`."""
        if not os.path.isfile(path):
            raise FileNotFoundError(f"No such file: {path!r}")
        return await self.send_document(peer, path, caption, _VIDEO_MIME)

    async def send_voice(self, peer: Peer, path: str, caption: str = "") -> Message:
        """Send a local audio file as a voice message and return the `Message`."""
        if not os.path.isfile(path):
            raise FileNotFoundError(f"No such file: {path!r}")
        return await self.send_document(peer, path, caption, _VOICE_MIME)

    async def send_sticker(self, peer: Peer, path: str) -> Message:
        """Send a local sticker file and return the `Message`."""
        if not os.path.isfile(path):
            raise FileNotFoundError(f"No such file: {path!r}")
        return await self.send_document(peer, path, "", _STICKER_MIME)

    @staticmethod
    def _detect_mime(path: str) -> str:
        """Detect MIME from magic bytes (first 64 bytes) then fall back to extension."""
        header = b""
        try:
            with open(path, "rb") as fh:
                header = fh.read(64)
        except OSError:
            pass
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
            (b"7z\xbc\xaf'\x1c", "application/x-7z-compressed"),
            (b"Rar!",             "application/x-rar-compressed"),
        ]
        for sig, mime in sigs:
            if header.startswith(sig):
                return mime
        # Extension fallback
        guessed, _ = mimetypes.guess_type(path)
        return guessed or "application/octet-stream"
