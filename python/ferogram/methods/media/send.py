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
import os
from typing import Any, overload

from ..._wire import _rand_i64
from ...transfer import _STICKER_MIME
from ...types import Message, ParseMode, Peer
from . import _source as src
from .meta import audio_attr


class SendMediaMethods:
    """Sending photos, videos, audio, documents, albums, locations and contacts."""

    @overload
    async def send_file(self, peer: Peer, file: list, caption: str | list[str] = "",
                        mime_type: str | None = None, **options: Any) -> list[Message]: ...

    @overload
    async def send_file(self, peer: Peer, file: Any, caption: str = "", mime_type: str | None = None,
                        **options: Any) -> Message: ...

    async def send_file(self, peer, file, caption="", mime_type=None, *,
                        parse_mode: ParseMode | str | None = None,
                        reply_to: int | Message | None = None,
                        reply_markup=None,
                        silent: bool = False,
                        schedule_date: int | None = None,
                        send_as: Any = None,
                        noforwards: bool = False,
                        background: bool = False,
                        clear_draft: bool = False,
                        force_document: bool = False,
                        voice_note: bool = False,
                        video_note: bool = False,
                        animation: bool = False,
                        file_name: str | None = None,
                        attributes: list | None = None,
                        thumb: Any = None,
                        spoiler: bool = False,
                        ttl: int | None = None,
                        duration: float | None = None,
                        width: int | None = None,
                        height: int | None = None,
                        on_progress=None,
                        handle=None):
        """Send a file and return the `Message`. This is the one method behind
        `send_photo()`, `send_video()`, `send_document()` and the other media
        shortcuts.

        `file` can be

        * a path,
        * an `http://` or `https://` URL, which Telegram downloads itself,
        * `bytes` or a binary file object,
        * a `Message`, `Photo` or `Document` you got from Telegram, to send the
          same file again without uploading it (if Telegram answers
          `FILE_REFERENCE_EXPIRED`, fetch the message again),
        * a list of any of these, which sends an album and returns a list of
          messages.

        The type is picked from the content: JPEG and PNG go out as photos, GIFs
        as animations, other video and audio as such, and everything else as a
        document. Use `force_document=True` to keep a photo uncompressed,
        `voice_note=True` for a voice message, `video_note=True` for a round
        video and `animation=True` for a muted looping video.

        `caption` is parsed with `parse_mode` like message text. For an album a
        string becomes the caption of the first item and a list gives one caption
        per item. An album takes 2 to 10 files and cannot have a `reply_markup`.

        `mime_type` and `file_name` override what is detected. `duration`,
        `width` and `height` describe video and audio, and `attributes` is a list
        of raw TL document attributes that replace generated ones of the same
        type. `thumb` is a path, bytes or file object with a thumbnail. `spoiler`
        hides the media behind a blur and `ttl` makes it disappear that many
        seconds after it is opened.

        `reply_to` is a message ID or a `Message`. The remaining options work as
        in `send_message()`. `on_progress(done, total)` and `handle` work as in
        `upload_file()` and apply to each file of an album in turn.
        """
        kwargs = dict(
            parse_mode=parse_mode, reply_to=reply_to, reply_markup=reply_markup, silent=silent,
            schedule_date=schedule_date, send_as=send_as, noforwards=noforwards,
            background=background, clear_draft=clear_draft, mime_type=mime_type,
            file_name=file_name, attributes=attributes, thumb=thumb, spoiler=spoiler, ttl=ttl,
            duration=duration, width=width, height=height, on_progress=on_progress, handle=handle,
        )
        flags = dict(force_document=force_document, voice_note=voice_note,
                     video_note=video_note, animation=animation)
        if isinstance(file, (list, tuple)):
            return await self._send_album(peer, list(file), caption, flags, **kwargs)
        return await self._send_one(peer, file, caption, None, flags, **kwargs)

    async def send_photo(self, peer: Peer, file: Any, caption: str = "", **options: Any) -> Message:
        """Send an image as a photo. Telegram compresses it, so use
        `send_document()` to keep the original file.

        Takes the same arguments as `send_file()`.
        """
        return await self._send_one(peer, file, caption, "photo", {}, **self._media_options(options))

    async def send_video(self, peer: Peer, file: Any, caption: str = "", **options: Any) -> Message:
        """Send a video. Takes the same arguments as `send_file()`."""
        return await self._send_one(peer, file, caption, "video", {}, **self._media_options(options))

    async def send_document(self, peer: Peer, file: Any, caption: str = "", mime_type: str | None = None,
                            **options: Any) -> Message:
        """Send a file as a document, without compression or preview.

        Takes the same arguments as `send_file()`.
        """
        options["mime_type"] = mime_type
        return await self._send_one(peer, file, caption, "document", {}, **self._media_options(options))

    async def send_audio(self, peer: Peer, file: Any, caption: str = "", *,
                         title: str | None = None, performer: str | None = None,
                         **options: Any) -> Message:
        """Send an audio file as a music track.

        `title`, `performer` and `duration` (seconds) are filled in from the
        file's tags when you leave them out and the optional `mutagen` package is
        installed. The other arguments are those of `send_file()`.
        """
        return await self._send_one(peer, file, caption, "audio", {}, title=title, performer=performer,
                                    **self._media_options(options))

    async def send_voice(self, peer: Peer, file: Any, caption: str = "", **options: Any) -> Message:
        """Send audio as a voice message. Takes the same arguments as `send_file()`."""
        return await self._send_one(peer, file, caption, "voice", {}, **self._media_options(options))

    async def send_sticker(self, peer: Peer, file: Any, **options: Any) -> Message:
        """Send a `.webp` or `.tgs` sticker file. Takes the same arguments as `send_file()`."""
        options.setdefault("mime_type", _STICKER_MIME)
        return await self._send_one(peer, file, "", "sticker", {}, **self._media_options(options))

    async def send_location(self, peer: Peer, latitude: float, longitude: float, *,
                            title: str | None = None, address: str | None = None,
                            live_period: int | None = None, heading: int | None = None,
                            proximity_radius: int | None = None, accuracy: int | None = None,
                            reply_to: int | Message | None = None, reply_markup=None,
                            silent: bool = False, schedule_date: int | None = None,
                            send_as: Any = None, noforwards: bool = False) -> Message:
        """Send a map location, a venue or a live location.

        Give `title` and `address` to send a venue. Give `live_period` (seconds,
        60 to 86400) to share a live location. `heading` is the direction of
        travel in degrees, `proximity_radius` the radius in meters for proximity
        alerts and `accuracy` the radius of uncertainty in meters. The other
        options work as in `send_message()`.
        """
        geo: dict = {"_": "inputGeoPoint", "lat": float(latitude), "long": float(longitude)}
        if accuracy is not None:
            geo["accuracy_radius"] = accuracy
        if live_period is not None:
            if title is not None or address is not None:
                raise ValueError("a live location cannot have a title or address")
            media: dict = {"_": "inputMediaGeoLive", "geo_point": geo, "period": live_period}
            if heading is not None:
                media["heading"] = heading
            if proximity_radius is not None:
                media["proximity_notification_radius"] = proximity_radius
        elif title is not None or address is not None:
            media = {"_": "inputMediaVenue", "geo_point": geo, "title": title or "", "address": address or "",
                     "provider": "", "venue_id": "", "venue_type": ""}
        else:
            media = {"_": "inputMediaGeoPoint", "geo_point": geo}
        return await self._send_input_media(
            peer, media, reply_to=reply_to, reply_markup=reply_markup, silent=silent,
            schedule_date=schedule_date, send_as=send_as, noforwards=noforwards,
        )

    async def send_contact(self, peer: Peer, phone_number: str, first_name: str, last_name: str = "", *,
                           vcard: str = "", reply_to: int | Message | None = None, reply_markup=None,
                           silent: bool = False, schedule_date: int | None = None,
                           send_as: Any = None, noforwards: bool = False) -> Message:
        """Send a contact card. `vcard` is an optional vCard with more details.
        The other options work as in `send_message()`.
        """
        media = {"_": "inputMediaContact", "phone_number": phone_number, "first_name": first_name,
                 "last_name": last_name, "vcard": vcard}
        return await self._send_input_media(
            peer, media, reply_to=reply_to, reply_markup=reply_markup, silent=silent,
            schedule_date=schedule_date, send_as=send_as, noforwards=noforwards,
        )

    @staticmethod
    def _media_options(options: dict) -> dict:
        """Check the keyword arguments of a shortcut like `send_photo()`."""
        allowed = {
            "parse_mode", "reply_to", "reply_markup", "silent", "schedule_date", "send_as",
            "noforwards", "background", "clear_draft", "mime_type", "file_name", "attributes",
            "thumb", "spoiler", "ttl", "duration", "width", "height", "on_progress", "handle",
        }
        unknown = set(options) - allowed
        if unknown:
            raise TypeError(f"unexpected keyword argument {sorted(unknown)[0]!r}")
        return options

    async def _send_input_media(self, peer: Peer, media: dict, text: str = "",
                                entities: list | None = None, **options: Any) -> Message:
        input_peer = await self._resolve_peer(peer)
        req: dict = {
            "_": "messages.sendMedia",
            "peer": input_peer,
            "media": media,
            "message": text,
            "random_id": _rand_i64(),
        }
        if entities:
            req["entities"] = entities
        await self._apply_send_options(req, **options)
        resp = await self._rpc(req)
        return self._extract_sent_message(resp, text=text, peer_id=input_peer)

    async def _send_one(self, peer: Peer, file: Any, caption: str, kind: str | None, flags: dict, *,
                        parse_mode=None, mime_type=None, file_name=None, attributes=None, thumb=None,
                        spoiler=False, ttl=None, duration=None, width=None, height=None,
                        on_progress=None, handle=None, title=None, performer=None,
                        **options: Any) -> Message:
        text, entities = self._parse_text(caption, parse_mode)
        input_peer = await self._resolve_peer(peer)
        media = await self._build_media(
            file, kind, flags, mime_type=mime_type, file_name=file_name,
            attributes=attributes, thumb=thumb, spoiler=spoiler, ttl=ttl, duration=duration,
            width=width, height=height, on_progress=on_progress, handle=handle,
            title=title, performer=performer,
        )
        return await self._send_input_media(input_peer, media, text, entities, **options)

    async def _send_album(self, peer: Peer, files: list, caption, flags: dict, *,
                          parse_mode=None, reply_markup=None, mime_type=None, file_name=None,
                          attributes=None, thumb=None, spoiler=False, ttl=None, duration=None,
                          width=None, height=None, on_progress=None, handle=None,
                          **options: Any) -> list[Message]:
        if not 1 <= len(files) <= 10:
            raise ValueError("an album takes 1 to 10 files")
        if reply_markup is not None:
            raise ValueError("an album cannot have a reply_markup")
        if isinstance(caption, (list, tuple)):
            captions = list(caption)[:len(files)]
        else:
            captions = [caption]
        captions += [""] * (len(files) - len(captions))
        parsed = [self._parse_text(c, parse_mode) for c in captions]
        input_peer = await self._resolve_peer(peer)
        if len(files) == 1:
            text, entities = parsed[0]
            media = await self._build_media(
                files[0], None, flags, mime_type=mime_type, file_name=file_name,
                attributes=attributes, thumb=thumb, spoiler=spoiler, ttl=ttl, duration=duration,
                width=width, height=height, on_progress=on_progress, handle=handle,
            )
            return [await self._send_input_media(input_peer, media, text, entities, **options)]
        items = []
        for item, (text, entities) in zip(files, parsed):
            media = await self._build_media(
                item, None, flags, mime_type=mime_type, file_name=file_name,
                attributes=attributes, thumb=thumb, spoiler=spoiler, ttl=ttl, duration=duration,
                width=width, height=height, on_progress=on_progress, handle=handle,
            )
            if media["_"] in src.NEEDS_UPLOAD_MEDIA:
                uploaded = await self._rpc({"_": "messages.uploadMedia", "peer": input_peer, "media": media})
                media = src.uploaded_to_input(uploaded, media)
            single: dict = {"_": "inputSingleMedia", "media": media, "random_id": _rand_i64(), "message": text}
            if entities:
                single["entities"] = entities
            items.append(single)
        req: dict = {"_": "messages.sendMultiMedia", "peer": input_peer, "multi_media": items}
        await self._apply_send_options(req, **options)
        resp = await self._rpc(req)
        return self._extract_sent_messages(resp)

    async def _build_media(self, file: Any, kind: str | None, flags: dict, *,
                           mime_type, file_name, attributes, thumb, spoiler, ttl, duration, width, height,
                           on_progress, handle, title=None, performer=None) -> dict:
        """Turn the `file` argument into an `inputMedia`, uploading it if needed."""
        if isinstance(file, dict):
            return file
        obj = src.media_object(file)
        if obj is not None:
            return src.reference_media(obj, spoiler, ttl)
        if src.is_url(file):
            mime = mime_type or src.url_mime(file)
            kind = kind or src.pick_kind(mime, **flags)
            media = {"_": "inputMediaPhotoExternal" if kind == "photo" else "inputMediaDocumentExternal", "url": file}
            if spoiler:
                media["spoiler"] = True
            if ttl is not None:
                media["ttl_seconds"] = ttl
            return media
        async with src.local_file(file, file_name) as (path, name):
            if mime_type is None:
                mime_type = await asyncio.to_thread(self._detect_mime, path)
            kind = kind or src.pick_kind(mime_type, **flags)
            mime_type = src.fix_mime(kind, mime_type)
            input_file = await self.upload_file(path, on_progress=on_progress, handle=handle)
            if kind == "photo":
                media = {"_": "inputMediaUploadedPhoto", "file": input_file}
            else:
                audio = None
                if kind == "audio":
                    audio = await asyncio.to_thread(audio_attr, path, title, performer, duration)
                media = {
                    "_": "inputMediaUploadedDocument",
                    "file": input_file,
                    "mime_type": mime_type,
                    "attributes": src.document_attributes(
                        kind, name, mime_type, duration=duration, width=width, height=height,
                        audio=audio, extra=attributes,
                    ),
                }
                if kind == "document":
                    media["force_file"] = True
                if thumb is not None:
                    async with src.local_file(thumb) as (thumb_path, _):
                        media["thumb"] = await self.upload_file(thumb_path)
            if spoiler:
                media["spoiler"] = True
            if ttl is not None:
                media["ttl_seconds"] = ttl
            return media

    @staticmethod
    def _detect_mime(path: str) -> str:
        """Detect MIME from magic bytes (first 64 bytes) then fall back to extension."""
        header = b""
        try:
            with open(path, "rb") as fh:
                header = fh.read(64)
        except OSError:
            pass
        return src.sniff_mime(header, path)
