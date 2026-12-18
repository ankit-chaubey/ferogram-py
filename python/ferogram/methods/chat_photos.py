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

"""Chat photo methods."""

from __future__ import annotations

from ..types import Peer


class ChatPhotoMethods:
    """Chat photo methods."""
    async def edit_chat_photo(self, peer: Peer, path: str) -> None:
        """Set the photo of a group, supergroup or channel.

        `path` is the path of a local image file, which is uploaded first.
        """
        input_peer = await self._resolve_peer(peer)
        file_input = await self.upload_file(path)
        t = input_peer.get("_", "")
        if "Channel" in t:
            await self._rpc({
                "_": "channels.editPhoto",
                "channel": input_peer,
                "photo": {"_": "inputChatUploadedPhoto", "file": file_input},
            })
        else:
            await self._rpc({
                "_": "messages.editChatPhoto",
                "chat_id": input_peer.get("chat_id", 0),
                "photo": {"_": "inputChatUploadedPhoto", "file": file_input},
            })

    async def get_chat_photos(self, peer: Peer, limit: int = 100) -> list[tuple[int, int, int]]:
        """Photo/avatar history for a group or channel (get_profile_photos only works for users).

        The current photo comes from the chat's full info, so it's returned
        even if every photo-change message has been deleted. Older photos
        come from `messageActionChatEditPhoto` service messages, so those
        are lost if the underlying messages were deleted; there's no other
        way to recover them.
        """
        input_peer = await self._resolve_peer(peer)
        photos: list[tuple[int, int, int]] = []
        seen_id: int | None = None

        t = input_peer.get("_", "")
        try:
            if "Channel" in t:
                full_result = await self._rpc({"_": "channels.getFullChannel", "channel": input_peer})
            else:
                full_result = await self._rpc({"_": "messages.getFullChat", "chat_id": input_peer.get("chat_id", 0)})
            full = full_result.get("full_chat", {}) if isinstance(full_result, dict) else {}
            current = full.get("chat_photo")
            if isinstance(current, dict) and current.get("_") == "photo":
                seen_id = current.get("id", 0)
                photos.append((current.get("id", 0), current.get("access_hash", 0), current.get("dc_id", 0)))
        except Exception as exc:
            # current photo is a nice-to-have; fall through to history regardless
            self._log.debug("get_chat_photos() current-photo lookup failed: %s", exc)

        result = await self._rpc({
            "_": "messages.search",
            "peer": input_peer,
            "q": "",
            "filter": {"_": "inputMessagesFilterChatPhotos"},
            "min_date": 0,
            "max_date": 0,
            "offset_id": 0,
            "add_offset": 0,
            "limit": limit,
            "max_id": 0,
            "min_id": 0,
            "hash": 0,
        })
        messages = result.get("messages", []) if isinstance(result, dict) else []
        for m in messages:
            action = m.get("action", {}) if isinstance(m, dict) else {}
            if action.get("_") != "messageActionChatEditPhoto":
                continue
            photo = action.get("photo", {})
            if not isinstance(photo, dict) or photo.get("_") != "photo":
                continue
            pid = photo.get("id", 0)
            if pid == seen_id:
                continue
            photos.append((pid, photo.get("access_hash", 0), photo.get("dc_id", 0)))

        return photos
