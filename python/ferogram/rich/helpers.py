# Copyright (c) Ankit Chaubey <ankitchaubey.dev@gmail.com>
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Helpers for rich messages: HTML and Markdown payloads, media URL scanning and uploads."""

from __future__ import annotations

import asyncio
import logging
import mimetypes
import os
import re
import tempfile
import urllib.request
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..client import Client


log = logging.getLogger("ferogram.rich")


def _rich_html(html: str, *, rtl: bool = False, noautolink: bool = False,
               files: list | None = None) -> dict:
    d: dict = {"_": "inputRichMessageHTML", "html": html}
    if rtl:
        d["rtl"] = True
    if noautolink:
        d["noautolink"] = True
    if files:
        d["files"] = files
    return d


def _rich_markdown(markdown: str, *, rtl: bool = False, noautolink: bool = False,
                   files: list | None = None) -> dict:
    d: dict = {"_": "inputRichMessageMarkdown", "markdown": markdown}
    if rtl:
        d["rtl"] = True
    if noautolink:
        d["noautolink"] = True
    if files:
        d["files"] = files
    return d


_MEDIA_EXTS: set[str] = {
    ".jpg", ".jpeg", ".png", ".webp", ".avif",
    ".mp4", ".mov", ".avi", ".mkv", ".webm", ".gif",
    ".mp3", ".ogg", ".m4a", ".flac", ".wav", ".aac",
}


_MIME_PHOTO: set[str] = {"image/jpeg", "image/png", "image/webp", "image/avif"}


_MIME_AUDIO: set[str] = {"audio/mpeg", "audio/ogg", "audio/mp4", "audio/flac",
                         "audio/wav", "audio/aac", "audio/x-m4a"}


_MIME_VIDEO: set[str] = {"video/mp4", "video/quicktime", "video/webm",
                         "video/x-msvideo", "video/x-matroska", "image/gif"}


def _guess_media_kind(path_or_url: str) -> str:
    mime, _ = mimetypes.guess_type(path_or_url.split("?")[0])
    if mime:
        if mime in _MIME_PHOTO:
            return "photo"
        if mime in _MIME_AUDIO:
            return "audio"
        if mime in _MIME_VIDEO:
            return "video"
    ext = os.path.splitext(path_or_url.split("?")[0])[1].lower()
    if ext in {".jpg", ".jpeg", ".png", ".webp", ".avif"}:
        return "photo"
    if ext in {".mp3", ".ogg", ".m4a", ".flac", ".wav", ".aac"}:
        return "audio"
    if ext in {".mp4", ".mov", ".avi", ".mkv", ".webm", ".gif", ".gifv"}:
        return "video"
    return "document"


def _scan_media_urls_html(html: str) -> list[tuple[str, str]]:
    """Return [(id, url)] for every media src= in an HTML rich message."""
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    for m in re.finditer(r'<(?:img|video|audio)[^>]+?src=["\']([^"\']+)["\']', html, re.I | re.S):
        url = m.group(1)
        if url.startswith("tg://") or url in seen:
            continue
        seen.add(url)
        found.append((f"media_{len(found)}", url))
    return found


def _scan_media_urls_markdown(md: str) -> list[tuple[str, str]]:
    """Return [(id, url)] for every media ![]() block in a Markdown rich message."""
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    for m in re.finditer(r'!\[[^\]]*\]\(\s*([^\s)]+)(?:\s+"[^"]*")?\s*\)', md):
        url = m.group(1)
        if url.startswith("tg://") or url in seen:
            continue
        ext = os.path.splitext(url.split("?")[0])[1].lower()
        if ext and ext not in _MEDIA_EXTS:
            continue
        seen.add(url)
        found.append((f"media_{len(found)}", url))
    return found


async def _fetch_url(url: str) -> str:
    """Download url to a temp file and return its path."""
    suffix = os.path.splitext(url.split("?")[0])[1] or ".bin"
    fd, path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    try:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, urllib.request.urlretrieve, url, path)
    except Exception as exc:
        os.unlink(path)
        raise RuntimeError(f"rich: cannot fetch {url!r}: {exc}") from exc
    return path


async def _upload_url_as_rich_file(client: "Client", id_str: str, url: str) -> dict | None:
    """Upload a media URL and return an inputRichFileDocument dict, or None on failure."""
    try:
        tmp = await _fetch_url(url)
    except RuntimeError as exc:
        log.warning("%s", exc)
        return None
    try:
        file_input = await client.upload_file(tmp)
        mime = mimetypes.guess_type(url.split("?")[0])[0] or "application/octet-stream"
        return {
            "_": "inputRichFileDocument",
            "id": id_str,
            "document": {
                "_": "inputMediaUploadedDocument",
                "file": file_input,
                "mime_type": mime,
                "attributes": [],
            },
        }
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass


async def _build_rich_files(
    client: "Client",
    media_pairs: list[tuple[str, str]],
    *,
    upload_media: bool,
) -> list[dict]:
    """Build the files= vector. Returns [] when upload_media is False."""
    if not upload_media or not media_pairs:
        return []
    results = []
    for id_str, url in media_pairs:
        if not (url.startswith("http://") or url.startswith("https://")):
            continue
        rf = await _upload_url_as_rich_file(client, id_str, url)
        if rf:
            results.append(rf)
    return results
