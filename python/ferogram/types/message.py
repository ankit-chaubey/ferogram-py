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
from typing import TYPE_CHECKING, Any

from ._util import _peer_to_id
from .chat import Chat
from .entity import MessageEntity
from .enums import ParseMode
from .media import Audio, Document, Media, Photo, Sticker, Video, Voice, parse_media
from .peer import Peer
from .user import User

if TYPE_CHECKING:
    from .inline import CallbackAnswer

_GROUP_LIMIT = 1_000_000_000


@dataclass
class Message:
    """A Telegram message.

    Messages that reach handlers or come back from client methods are bound to
    the client, so the helpers below work directly: `reply()`, `edit()`,
    `delete()` and so on. A `Message` built by hand has no client and raises
    `RuntimeError` when you call them.
    """
    id: int
    """Message ID, unique within the chat."""
    text: str
    """The message text, or the caption of a media message. Empty if there is none."""
    chat_id: int
    """ID of the chat the message is in, in the Bot API form described on `Chat`."""
    sender_id: int | None
    """ID of the sender, or None when Telegram sends none, such as for channel posts."""
    date: int
    """When the message was sent, as a Unix timestamp."""
    edit_date: int | None
    """When the message was last edited, as a Unix timestamp, or None if it never was."""
    reply_to_message_id: int | None
    """ID of the message this one replies to, or None."""
    forward_from_id: int | None
    """ID of the user or chat the message was forwarded from, or None if it isn't a forward or the origin is hidden."""
    media: Media | None
    """The attached media as a `Photo` or `Document` (or a subclass such as `Video`), or None."""
    entities: list[MessageEntity]
    """The formatted and special parts of the text, as `MessageEntity` objects."""
    views: int | None
    """View count of a channel post, or None."""
    via_bot_id: int | None
    """ID of the inline bot the message was sent through, or None."""
    grouped_id: int | None
    """ID shared by all messages of an album, or None."""
    out: bool
    """True if this account sent the message."""
    mentioned: bool
    """True if the message mentions this account."""
    silent: bool
    """True if the message was sent without a notification."""
    pinned: bool
    """True if the message is pinned."""
    raw: dict = field(default_factory=dict, repr=False)
    """The original TL dict."""
    _client: Any = field(default=None, repr=False, compare=False)

    @classmethod
    def from_tl(cls, d: dict) -> "Message":
        get = d.get
        reply_to = get("reply_to") or {}
        fwd = get("fwd_from") or {}
        from_id = get("from_id")
        return cls(
            id=get("id") or 0,
            text=get("message") or "",
            chat_id=_peer_to_id(get("peer_id")) or 0,
            sender_id=_peer_to_id(from_id) if from_id else None,
            date=get("date") or 0,
            edit_date=get("edit_date"),
            reply_to_message_id=reply_to.get("reply_to_msg_id") if isinstance(reply_to, dict) else None,
            forward_from_id=_peer_to_id(fwd.get("from_id")) if isinstance(fwd, dict) else None,
            media=parse_media(get("media")),
            entities=[MessageEntity.from_tl(e) for e in get("entities") or [] if isinstance(e, dict)],
            views=get("views"),
            via_bot_id=get("via_bot_id"),
            grouped_id=get("grouped_id"),
            out=bool(get("out")),
            mentioned=bool(get("mentioned")),
            silent=bool(get("silent")),
            pinned=bool(get("pinned")),
            raw=d,
        )

    def _cached(self, kind: str, key: int) -> dict | None:
        store = getattr(self._client, "_entities", None)
        return store.get((kind, key)) if store else None

    @property
    def chat(self) -> Chat:
        """The chat this message is in, from the entity cache.

        If the chat hasn't been seen yet, a stub that only has the ID is returned.
        Use `get_chat()` to fetch the full object.
        """
        cid = self.chat_id
        if cid > 0:
            found = self._cached("user", cid)
        elif cid > -_GROUP_LIMIT:
            found = self._cached("chat", -cid)
        else:
            found = self._cached("channel", -cid - _GROUP_LIMIT)
        return Chat.from_tl(found) if found else Chat.stub(cid, bool(self.raw.get("post")))

    @property
    def from_user(self) -> User | None:
        """The sender as a `User`, or None if the sender isn't a user or isn't cached.
        Use `get_sender()` to fetch it.
        """
        found = self._cached("user", self.sender_id) if self.sender_id and self.sender_id > 0 else None
        return User.from_tl(found) if found else None

    @property
    def args(self) -> str:
        """The text after the first word, stripped. For `"/echo hello there"` this is
        `"hello there"`. Empty string when there is nothing after the command.
        """
        parts = self.text.split(maxsplit=1)
        return parts[1].strip() if len(parts) > 1 else ""

    @property
    def caption(self) -> str | None:
        """The text of a media message, or None for messages without media."""
        return self.text if self.has_media else None

    @property
    def has_media(self) -> bool:
        """True if the message carries media."""
        return bool(self.raw.get("media"))

    @property
    def photo(self) -> Photo | None:
        """The media as a `Photo`, or None if it is something else."""
        return self.media if isinstance(self.media, Photo) else None

    @property
    def document(self) -> Document | None:
        """The media as a plain `Document`, or None. Videos, audio, voice notes and stickers have their own properties."""
        return self.media if type(self.media) is Document else None

    @property
    def video(self) -> Video | None:
        """The media as a `Video`, or None if it is something else."""
        return self.media if isinstance(self.media, Video) else None

    @property
    def audio(self) -> Audio | None:
        """The media as an `Audio`, or None if it is something else."""
        return self.media if isinstance(self.media, Audio) else None

    @property
    def voice(self) -> Voice | None:
        """The media as a `Voice`, or None if it is something else."""
        return self.media if isinstance(self.media, Voice) else None

    @property
    def sticker(self) -> Sticker | None:
        """The media as a `Sticker`, or None if it is something else."""
        return self.media if isinstance(self.media, Sticker) else None

    def _require_client(self) -> Any:
        if self._client is None:
            raise RuntimeError(
                "This Message isn't bound to a client. "
                "Methods only work on messages received from a dispatcher handler."
            )
        return self._client

    async def respond(self, text: str, *, parse_mode: ParseMode | str | None = None,
                      reply_markup: Any = None) -> "Message":
        """Send a new message to the same chat, without quoting.

        `parse_mode` is `"markdown"` or `"html"` and defaults to the client's
        setting. `reply_markup` attaches a keyboard. Returns the sent `Message`.
        """
        client = self._require_client()
        return await client.send_message(
            self.chat_id, text, parse_mode=parse_mode, reply_markup=reply_markup,
        )

    async def reply(self, text: str, *, parse_mode: ParseMode | str | None = None,
                    reply_markup: Any = None) -> "Message":
        """Send a message that quotes this one. Takes the same arguments as
        `respond()` and returns the sent `Message`."""
        client = self._require_client()
        return await client.send_message(
            self.chat_id, text, reply_to=self.id,
            parse_mode=parse_mode, reply_markup=reply_markup,
        )

    async def react(self, emoji: str) -> None:
        """React to this message with an emoji, for example `"👍"`."""
        client = self._require_client()
        await client.send_reaction(self.chat_id, self.id, emoji)

    async def download(self, path: str, *, on_progress: Any = None, handle: Any = None,
                       quality: "str | int" = "original", thumb: "bool | str | None" = None,
                       cdn: bool = False) -> str:
        """Download this message's media to `path` and return the path.

        `on_progress`, `handle`, `quality`, `thumb` and `cdn` work as in `download_media()`.
        """
        return await self._require_client().download_media(
            self.chat_id, self.id, path, on_progress=on_progress, handle=handle, quality=quality,
            thumb=thumb, cdn=cdn,
        )

    async def get_media_group(self) -> "list[Message]":
        """Return every message of the album this message belongs to, oldest first.

        A message that is not part of an album returns a list with only itself.
        """
        return await self._require_client().get_media_group(self.chat_id, self.id)

    async def delete(self, revoke: bool = True) -> None:
        """Delete this message.

        `revoke=False` removes it only for you in private chats and basic groups.
        In channels and supergroups messages are always deleted for everyone.
        """
        client = self._require_client()
        await client.delete_messages_in(self.chat_id, [self.id], revoke=revoke)

    async def edit(self, new_text: str, *, parse_mode: ParseMode | str | None = None) -> "Message":
        """Replace the text of this message and return the edited `Message`. Only
        works on messages sent by this account. This object keeps its old text.
        """
        client = self._require_client()
        return await client.edit_message(self.chat_id, self.id, new_text, parse_mode=parse_mode)

    async def pin(self, notify: bool = False) -> None:
        """Pin this message. Members are only notified if `notify=True`."""
        client = self._require_client()
        await client.pin_message(self.chat_id, self.id, notify=notify)

    async def forward_to(self, peer: Peer) -> "Message":
        """Forward this message to `peer` and return the new `Message`."""
        client = self._require_client()
        sent = await client.forward_messages(peer, self.chat_id, [self.id])
        return sent[0]

    async def get_sender(self) -> "User | None":
        """Fetch the sender as a `User`, or None if the message has no sender."""
        client = self._require_client()
        if self.sender_id is None:
            return None
        return await client.get_user(self.sender_id)

    async def get_chat(self) -> "Chat | None":
        """Fetch the chat this message belongs to."""
        client = self._require_client()
        return await client.get_chat(self.chat_id)

    async def get_reply_message(self) -> "Message | None":
        """Fetch the message this one replies to, or None if it isn't a reply."""
        client = self._require_client()
        if self.reply_to_message_id is None:
            return None
        return await client.get_message(self.chat_id, self.reply_to_message_id)

    async def reply_photo(self, path: str, caption: str = "", *,
                          parse_mode: ParseMode | str | None = None) -> "Message":
        """Send a local image as a photo that quotes this message.

        Arguments are the same as `send_photo()`. Returns the sent `Message`.
        """
        client = self._require_client()
        return await client.send_photo(
            self.chat_id, path, caption, parse_mode=parse_mode, reply_to=self.id,
        )

    async def reply_document(self, path: str, caption: str = "",
                              mime_type: str | None = None, *,
                              parse_mode: ParseMode | str | None = None) -> "Message":
        """Send a local file as a document that quotes this message.

        Arguments are the same as `send_document()`. Returns the sent `Message`.
        """
        client = self._require_client()
        return await client.send_document(
            self.chat_id, path, caption, mime_type, parse_mode=parse_mode, reply_to=self.id,
        )

    async def reply_file(self, file: Any, caption: str = "", **options: Any) -> Any:
        """Send a file, an album or any other media that quotes this message.

        Takes the same arguments as `send_file()`, so `file` can be a path, a URL,
        bytes or a list for an album. Returns the sent `Message`, or a list of them
        for an album.
        """
        client = self._require_client()
        options["reply_to"] = self.id
        return await client.send_file(self.chat_id, file, caption, **options)

    async def copy(self, peer: Peer, **options: Any) -> "Message":
        """Send a copy of this message to `peer` without the "Forwarded from" header
        and return the new `Message`.

        The keyword arguments are those of `forward_messages()`, such as `silent`,
        `schedule_date` and `drop_media_captions`. To send the same media with a new
        caption use `send_file(peer, message, caption)`.
        """
        client = self._require_client()
        sent = await client.forward_messages(peer, self.chat_id, [self.id], drop_author=True, **options)
        return sent[0]

    async def click(self, button: "int | tuple[int, int] | str | None" = None, *,
                    data: "bytes | str | None" = None) -> "CallbackAnswer | Message | str":
        """Press a button of this message.

        Pick the button by position (`click(0)`, counted across all rows), by
        `(row, column)`, by its text (`click("Next")`) or by its callback `data`.
        With none of them the first button is pressed. What you get back depends on
        the button:

        * a callback or game button returns the bot's `CallbackAnswer`,
        * a URL or web app button returns its URL and a copy button its text, as a `str`,
        * a button of a reply keyboard sends its text and returns the sent `Message`.

        A callback button that asks for your 2FA password raises `ValueError`.
        """
        client = self._require_client()
        target = self._find_button(button, data)
        kind = target.get("type") or {}
        name = kind.get("_", "buttonTypeDefault")
        if name == "inlineButtonTypeCallback":
            if kind.get("requires_password"):
                raise ValueError("this button asks for your 2FA password, which click() does not support")
            return await client.request_callback_answer(self.chat_id, self.id, kind.get("data", b""))
        if name == "inlineButtonTypeGame":
            return await client.request_callback_answer(self.chat_id, self.id, game=True)
        if name in ("inlineButtonTypeUrl", "inlineButtonTypeWebView", "buttonTypeSimpleWebView"):
            return kind["url"]
        if name == "inlineButtonTypeCopy":
            return kind["copy_text"]
        if name == "buttonTypeDefault":
            return await client.send_message(self.chat_id, target["text"])
        raise ValueError(f"click() cannot press a {name!r} button")

    def _find_button(self, button: Any, data: Any) -> dict:
        markup = self.raw.get("reply_markup") or {}
        rows = [[b for b in row.get("buttons") or []] for row in markup.get("rows") or []]
        flat = [b for row in rows for b in row]
        if not flat:
            raise ValueError("this message has no buttons")
        if data is not None:
            wanted = data.encode() if isinstance(data, str) else bytes(data)
            for b in flat:
                if (b.get("type") or {}).get("data") == wanted:
                    return b
            raise ValueError("no button has that callback data")
        if button is None:
            button = 0
        try:
            if isinstance(button, str):
                for b in flat:
                    if b.get("text") == button:
                        return b
                raise ValueError(f"no button with the text {button!r}")
            if isinstance(button, tuple):
                row, col = button
                return rows[row][col]
            return flat[button]
        except IndexError:
            raise ValueError(f"no button at {button!r}") from None

    def __repr__(self) -> str:
        return f"Message(id={self.id}, text={self.text[:40]!r})"
