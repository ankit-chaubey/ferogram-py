# Copyright (c) Ankit Chaubey <ankitchaubey.dev@gmail.com>
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Client methods for rich messages."""

from __future__ import annotations

from .._internal import _markup_to_dict
from .._wire import _rand_i64
from ..types import Message, Peer
from .helpers import (
    _build_rich_files,
    _rich_html,
    _rich_markdown,
    _scan_media_urls_html,
    _scan_media_urls_markdown,
)


class _RichMixin:
    """Rich message methods mixed into Client."""

    async def send_rich_message(
        self,
        peer: Peer,
        content: str,
        *,
        mode: str = "markdown",
        rtl: bool = False,
        noautolink: bool = False,
        upload_media: bool = False,
        silent: bool = False,
        noforwards: bool = False,
        reply_to: int | None = None,
        reply_markup=None,
        schedule_date: int | None = None,
        send_as: str | None = None,
        effect: int | None = None,
    ) -> Message:
        """Send a rich message (inputRichMessageMarkdown or inputRichMessageHTML).

        mode="markdown" (default) or "html". See module docstring for full syntax.
        Set upload_media=True to pre-upload referenced HTTP/HTTPS media; leave
        False for public URLs since the server fetches them directly.
        """
        input_peer = await self._resolve_peer(peer)

        if mode in ("markdown", "md"):
            media_pairs = _scan_media_urls_markdown(content)
        else:
            media_pairs = _scan_media_urls_html(content)

        files = await _build_rich_files(self, media_pairs, upload_media=upload_media)

        if mode in ("markdown", "md"):
            rich = _rich_markdown(content, rtl=rtl, noautolink=noautolink,
                                  files=files or None)
        else:
            rich = _rich_html(content, rtl=rtl, noautolink=noautolink,
                              files=files or None)

        req: dict = {
            "_": "messages.sendMessage",
            "peer": input_peer,
            "message": "",
            "random_id": _rand_i64(),
            "rich_message": rich,
        }
        if silent:
            req["silent"] = True
        if noforwards:
            req["noforwards"] = True
        if reply_to is not None:
            req["reply_to"] = {"_": "inputReplyToMessage", "reply_to_msg_id": reply_to}
        if reply_markup is not None:
            req["reply_markup"] = _markup_to_dict(reply_markup)
        if schedule_date is not None:
            req["schedule_date"] = schedule_date
        if send_as is not None:
            req["send_as"] = await self._resolve_peer(send_as)
        if effect is not None:
            req["effect"] = effect

        resp = await self._rpc(req)
        return self._extract_sent_message(resp, peer_id=input_peer)

    async def edit_rich_message(
        self,
        peer: Peer,
        message_id: int,
        content: str,
        *,
        mode: str = "markdown",
        rtl: bool = False,
        noautolink: bool = False,
        upload_media: bool = False,
    ) -> None:
        """Edit an existing rich message (messages.editMessage flag 23)."""
        input_peer = await self._resolve_peer(peer)

        if mode in ("markdown", "md"):
            media_pairs = _scan_media_urls_markdown(content)
        else:
            media_pairs = _scan_media_urls_html(content)

        files = await _build_rich_files(self, media_pairs, upload_media=upload_media)

        if mode in ("markdown", "md"):
            rich = _rich_markdown(content, rtl=rtl, noautolink=noautolink,
                                  files=files or None)
        else:
            rich = _rich_html(content, rtl=rtl, noautolink=noautolink,
                              files=files or None)

        await self._rpc({
            "_": "messages.editMessage",
            "peer": input_peer,
            "id": message_id,
            "rich_message": rich,
        })

    async def send_rich_message_draft(
        self,
        peer: Peer,
        content: str,
        draft_id: int,
        *,
        mode: str = "markdown",
        rtl: bool = False,
        noautolink: bool = False,
        message_thread_id: int | None = None,
    ) -> bool:
        """Stream a partial rich message as a 30-second ephemeral draft.

        Maps to messages.saveDraft with rich_message flag (flag 9). Call
        repeatedly while generating content with the same draft_id to animate
        updates. Call send_rich_message() when complete to persist the message.
        """
        input_peer = await self._resolve_peer(peer)

        if mode in ("markdown", "md"):
            rich = _rich_markdown(content, rtl=rtl, noautolink=noautolink)
        else:
            rich = _rich_html(content, rtl=rtl, noautolink=noautolink)

        req: dict = {
            "_": "messages.saveDraft",
            "peer": input_peer,
            "message": "",
            "rich_message": rich,
        }
        if message_thread_id is not None:
            req["reply_to"] = {
                "_": "inputReplyToMessage",
                "reply_to_msg_id": message_thread_id,
            }

        await self._rpc(req)
        return True

    async def get_rich_message(self, peer: Peer, message_id: int) -> dict:
        """Fetch the parsed RichMessage block tree for a message (messages.getRichMessage)."""
        input_peer = await self._resolve_peer(peer)
        return await self._rpc({
            "_": "messages.getRichMessage",
            "peer": input_peer,
            "id": message_id,
        })
