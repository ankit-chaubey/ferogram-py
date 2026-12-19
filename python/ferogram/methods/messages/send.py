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

"""Sending, editing, deleting and forwarding messages."""

from __future__ import annotations

import warnings
from typing import Any

from ..._internal import _markup_to_dict, _reply_to_dict
from ..._wire import _rand_i64
from ...raw import tl as _tl
from ...raw.generated._tl_schema import _SCHEMA
from ...types import ChatAction, Message, ParseMode, Peer


class MessageSendMethods:
    """Sending, editing, deleting and forwarding messages."""
    async def send_message(self, peer: Peer, text: str, *,
                           parse_mode: ParseMode | str | None = None,
                           reply_to: int | Message | None = None,
                           reply_markup=None,
                           no_webpage: bool = True,
                           silent: bool = False,
                           schedule_date: int | None = None,
                           send_as: Any = None,
                           noforwards: bool = False,
                           background: bool = False,
                           clear_draft: bool = False,
                           effect: int | None = None,
                           invert_media: bool = False) -> Message:
        """Send a text message and return it as a `Message`.

        `text` is parsed with `parse_mode` (`"markdown"` or `"html"`). If you pass
        none, the client's default is used, and with no default the text is sent as
        is.

        `reply_to` is the ID of the message to quote, or the `Message` itself. `reply_markup` attaches a
        keyboard such as `InlineKeyboard`. `no_webpage` (default True) turns off
        the link preview, and `invert_media` shows the preview above the text.
        `silent` sends without a notification. `schedule_date` is a Unix timestamp
        that schedules the message. `send_as` sends on behalf of another peer, for
        example a channel you own. `noforwards` blocks forwarding and saving.
        `clear_draft` clears the draft in that chat. `effect` is the ID of a
        message effect. `background` sets Telegram's background flag.
        """
        plain, entities = self._parse_text(text, parse_mode)
        input_peer = await self._resolve_peer(peer)
        req: dict = {
            "_": "messages.sendMessage",
            "peer": input_peer,
            "message": plain,
            "random_id": _rand_i64(),
            "entities": entities,
        }
        if no_webpage:
            req["no_webpage"] = True
        if invert_media:
            req["invert_media"] = True
        if effect is not None:
            req["effect"] = effect
        await self._apply_send_options(
            req, reply_to=reply_to, reply_markup=reply_markup, silent=silent,
            schedule_date=schedule_date, send_as=send_as, noforwards=noforwards,
            background=background, clear_draft=clear_draft,
        )
        resp = await self._rpc(req)
        return self._extract_sent_message(resp, text=plain, peer_id=input_peer)

    async def _apply_send_options(self, req: dict, *, reply_to=None, reply_markup=None,
                                  silent: bool = False, schedule_date: int | None = None,
                                  send_as: Any = None, noforwards: bool = False,
                                  background: bool = False, clear_draft: bool = False) -> None:
        """Add the options every send request shares to `req`."""
        if silent:
            req["silent"] = True
        if noforwards:
            req["noforwards"] = True
        if background:
            req["background"] = True
        if clear_draft:
            req["clear_draft"] = True
        if schedule_date is not None:
            req["schedule_date"] = schedule_date
        if send_as is not None:
            req["send_as"] = await self._resolve_peer(send_as)
        if reply_to is not None:
            req["reply_to"] = _reply_to_dict(reply_to)
        if reply_markup is not None:
            req["reply_markup"] = _markup_to_dict(reply_markup)

    async def send_to_self(self, text: str, **options: Any) -> Message:
        """Send a text message to your Saved Messages and return it.

        Takes the keyword arguments of `send_message()`.
        """
        return await self.send_message("me", text, **options)

    async def edit_message(self, peer: Peer, message_id: int, new_text: str, *,
                           parse_mode: ParseMode | str | None = None,
                           reply_markup=None,
                           no_webpage: bool = True) -> Message:
        """Edit the text of a message you sent and return the edited `Message`.

        `new_text` is parsed like in `send_message()`. Pass `reply_markup` to
        change the keyboard and `no_webpage=False` to allow the link preview.
        Telegram rejects edits to messages you did not send.
        """
        plain, entities = self._parse_text(new_text, parse_mode)
        input_peer = await self._resolve_peer(peer)
        req: dict = {
            "_": "messages.editMessage",
            "peer": input_peer,
            "id": message_id,
            "message": plain,
        }
        if no_webpage:
            req["no_webpage"] = True
        if entities:
            req["entities"] = entities
        if reply_markup is not None:
            req["reply_markup"] = _markup_to_dict(reply_markup)
        resp = await self._rpc(req)
        return self._extract_edited_message(resp, message_id, plain, input_peer)

    async def delete_message(self, message_id: int, revoke: bool = True, *, peer: Peer = None) -> None:
        """Delete one message. See `delete_messages()`."""
        await self.delete_messages([message_id], revoke, peer=peer)

    async def delete_messages(self, message_ids: list[int], revoke: bool = True, *, peer: Peer = None) -> None:
        """Delete messages by ID.

        Pass `peer` for messages in channels and supergroups. Without `peer` the IDs
        are treated as private chat or basic group message IDs, which are shared
        across all such chats, so a channel message ID can match an unrelated private
        message. Calling without `peer` warns and will stop being allowed.
        `revoke=True` (default) deletes the message for
        everyone where Telegram allows it, and `revoke=False` removes it only for
        you. Channel and supergroup messages are always deleted for everyone.
        """
        if peer is not None:
            await self.delete_messages_in(peer, message_ids, revoke)
            return
        warnings.warn(
            "delete_messages without peer treats the IDs as private chat or basic group "
            "message IDs and can delete the wrong message. Pass peer=, which will "
            "become required.",
            FutureWarning, stacklevel=3,
        )
        await self._rpc({
            "_": "messages.deleteMessages",
            "id": message_ids,
            "revoke": revoke,
        })

    async def delete_messages_in(self, peer: Peer, message_ids: list[int], revoke: bool = True) -> None:
        """Delete messages in a specific chat, using channels.deleteMessages for channels/supergroups."""
        input_peer = await self._resolve_peer(peer)
        t = input_peer.get("_", "")
        if t == "inputPeerChannel":
            channel_id = input_peer["channel_id"]
            req_bytes = _tl.serialize({
                "_": "channels.deleteMessages",
                "channel": {
                    "_": "inputChannel",
                    "channel_id": channel_id,
                    "access_hash": input_peer.get("access_hash", 0),
                },
                "id": message_ids,
            }, _SCHEMA)
            # channels.deleteMessages returns a channel-scoped
            # AffectedMessages - the generic rpc_call auto-feed can't tell
            # that apart from a global one, only this call site knows
            # channel_id, so route it through the dedicated method instead.
            await self._conn.delete_channel_messages(req_bytes, channel_id)
        else:
            await self._rpc({
                "_": "messages.deleteMessages",
                "id": message_ids,
                "revoke": revoke,
            })

    async def forward_messages(self, destination: str, source: str, message_ids: list[int], *,
                               silent: bool = False,
                               drop_author: bool = False,
                               drop_media_captions: bool = False,
                               noforwards: bool = False,
                               background: bool = False,
                               schedule_date: int | None = None,
                               send_as: Any = None) -> list[Message]:
        """Forward messages from `source` to `destination` and return the new messages.

        `message_ids` are IDs in `source`. `drop_author=True` sends the messages
        without the "Forwarded from" header, which copies them, and
        `drop_media_captions` removes captions. `silent`, `noforwards`,
        `schedule_date` and `send_as` work as in `send_message()`.
        """
        from_peer = await self._resolve_peer(source)
        to_peer   = await self._resolve_peer(destination)
        req: dict = {
            "_": "messages.forwardMessages",
            "from_peer": from_peer,
            "to_peer": to_peer,
            "id": message_ids,
            "random_id": [_rand_i64() for _ in message_ids],
        }
        if silent:
            req["silent"] = True
        if drop_author:
            req["drop_author"] = True
        if drop_media_captions:
            req["drop_media_captions"] = True
        if noforwards:
            req["noforwards"] = True
        if background:
            req["background"] = True
        if schedule_date is not None:
            req["schedule_date"] = schedule_date
        if send_as is not None:
            req["send_as"] = await self._resolve_peer(send_as)
        return self._extract_sent_messages(await self._rpc(req))

    async def send_dice(self, peer: Peer, emoticon: str = "🎲", **options: Any) -> Message:
        """Send an animated dice and return the `Message`. `emoticon` picks the kind,
        for example `"🎲"` (default), `"🎯"`, `"🏀"`, `"⚽"`, `"🎳"` or `"🎰"`.

        The keyword arguments are those of `send_message()` that apply to media:
        `reply_to`, `reply_markup`, `silent`, `schedule_date`, `send_as` and so on.
        """
        return await self._send_input_media(peer, {"_": "inputMediaDice", "emoticon": emoticon}, **options)

    async def send_chat_action(self, peer: Peer, action: "ChatAction | str") -> None:
        """Show a chat action such as "typing" to the other side.

        `action` is a `ChatAction` or its string value, for example `"typing"`,
        `"upload_photo"`, `"record_audio"` or `"cancel"`. Telegram clears the
        indicator after a few seconds, so repeat the call during long work.
        """
        input_peer = await self._resolve_peer(peer)
        action_str = str(action)
        action_map = {
            "typing": "sendMessageTypingAction",
            "record_video": "sendMessageRecordVideoAction",
            "upload_video": "sendMessageUploadVideoAction",
            "record_audio": "sendMessageRecordAudioAction",
            "upload_audio": "sendMessageUploadAudioAction",
            "upload_photo": "sendMessageUploadPhotoAction",
            "upload_document": "sendMessageUploadDocumentAction",
            "find_location": "sendMessageGeoLocationAction",
            "record_round": "sendMessageRecordRoundAction",
            "upload_round": "sendMessageUploadRoundAction",
            "record_video_note": "sendMessageRecordRoundAction",
            "upload_video_note": "sendMessageUploadRoundAction",
            "choose_sticker": "sendMessageChooseStickerAction",
            "cancel": "sendMessageCancelAction",
        }
        tl_action = action_map.get(action_str, action_str)
        action_obj: dict = {"_": tl_action}
        if tl_action.startswith("sendMessageUpload"):
            action_obj["progress"] = 0
        await self._rpc({
            "_": "messages.setTyping",
            "peer": input_peer,
            "action": action_obj,
        })
