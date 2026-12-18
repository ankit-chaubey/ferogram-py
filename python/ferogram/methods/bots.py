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


"""Bot API style helpers: commands, inline queries, callbacks, mini apps, invoices."""

from __future__ import annotations

from .._inline import _inline_message_id_to_tl, _inline_tuple_to_tl
from .._internal import _markup_to_dict
from .._wire import _rand_i64
from ..types import (
    BotInfo,
    InlineArticle,
    InlineDocument,
    InlineMessageId,
    InlinePhoto,
    Message,
    Peer,
)
from ..types.inline import _inline_result_to_tuple


class BotMethods:
    """Bot API style helpers: commands, inline queries, callbacks, mini apps, invoices."""

    async def set_bot_commands(self, commands: list[tuple[str, str]], lang_code: str = "") -> None:
        """Set the bot's command list for the default scope.

        `commands` is a list of `(command, description)` tuples, without the leading
        slash. `lang_code` limits the list to one language, and the empty default applies
        to all users without a more specific list.
        """
        await self._rpc({
            "_": "bots.setBotCommands",
            "scope": {"_": "botCommandScopeDefault"},
            "lang_code": lang_code,
            "commands": [{"_": "botCommand", "command": c, "description": d} for c, d in commands],
        })

    async def delete_bot_commands(self, lang_code: str = "") -> None:
        """Remove the bot's command list for the default scope.

        `lang_code` selects which language's list to remove.
        """
        await self._rpc({
            "_": "bots.resetBotCommands",
            "scope": {"_": "botCommandScopeDefault"},
            "lang_code": lang_code,
        })

    async def set_bot_info(self, name: str | None = None, about: str | None = None,
                           description: str | None = None, lang_code: str = "") -> None:
        """Change the bot's profile texts.

        `name` is the display name, `about` is the short text shown on the bot's
        profile, and `description` is the text shown in an empty chat with the bot.
        Arguments left as None are not changed. `lang_code` selects the language the
        texts apply to.
        """
        req: dict = {"_": "bots.setBotInfo", "lang_code": lang_code}
        if name is not None:
            req["name"] = name
        if about is not None:
            req["about"] = about
        if description is not None:
            req["description"] = description
        await self._rpc(req)

    async def get_bot_info(self, lang_code: str = "") -> BotInfo:
        """Return the bot's name, about text and description as a `BotInfo`.

        `lang_code` selects the language.
        """
        result = await self._rpc({"_": "bots.getBotInfo", "lang_code": lang_code})
        return BotInfo.from_tl(result if isinstance(result, dict) else {})

    async def answer_callback_query(self, query_id: int, text: str | None = None,
                                    alert: bool = False, cache_time: int = 0) -> None:
        """Answer the callback query that a user triggered by tapping an inline button.

        `query_id` is the ID of the query. If `text` is given, it is shown to the user,
        as a popup alert when `alert` is True and as a short notification otherwise.
        `cache_time` is how many seconds the client may cache the answer.

        Always answer callback queries, even without text, so the button stops showing a
        loading indicator.
        """
        req: dict = {
            "_": "messages.setBotCallbackAnswer",
            "query_id": query_id,
            "alert": alert,
            "cache_time": cache_time,
        }
        if text:
            req["message"] = text
        await self._rpc(req)

    async def answer_inline_query(self, query_id: int,
                                   results: "list[InlineArticle | InlinePhoto | InlineDocument | tuple]",
                                   cache_time: int = 300, is_personal: bool = False,
                                   next_offset: str | None = None,
                                   switch_pm: "tuple[str, str] | None" = None) -> None:
        """Answer an inline query with a list of results.

        `results` can hold `InlineArticle`, `InlinePhoto` and `InlineDocument` objects
        or raw result tuples. `cache_time` is how many seconds the results may be cached,
        and `is_personal` marks them as specific to the user who sent the query.
        `next_offset` is the offset the client sends back to load more results.
        `switch_pm` is a `(text, start_param)` tuple that shows a button above the
        results, which opens a private chat with the bot and starts it with
        `start_param`.
        """
        raw = [_inline_result_to_tuple(r) for r in results]
        tl_results = [_inline_tuple_to_tl(r) for r in raw]
        req: dict = {
            "_": "messages.setInlineBotResults",
            "query_id": query_id,
            "results": tl_results,
            "cache_time": cache_time,
            "private": is_personal,
        }
        if next_offset is not None:
            req["next_offset"] = next_offset
        if switch_pm:
            req["switch_pm"] = {"_": "inlineBotSwitchPM", "text": switch_pm[0], "start_param": switch_pm[1]}
        await self._rpc(req)

    async def answer_inline_query_articles(self, query_id: int, articles: "list[tuple[str, str, str]]",
                                            cache_time: int = 300, is_personal: bool = False,
                                            next_offset: str | None = None) -> None:
        """Answer an inline query with plain text articles.

        Each item in `articles` is a `(title, description, message_text)` tuple. Tapping
        a result sends `message_text`. Result IDs are the item positions, starting at 0.
        `cache_time`, `is_personal` and `next_offset` work as in `answer_inline_query()`.
        """
        tl_results = [
            {"_": "inputBotInlineResult",
             "id": str(i),
             "type": "article",
             "title": title,
             "description": desc,
             "send_message": {"_": "inputBotInlineMessageText", "message": text}}
            for i, (title, desc, text) in enumerate(articles)
        ]
        req: dict = {
            "_": "messages.setInlineBotResults",
            "query_id": query_id,
            "results": tl_results,
            "cache_time": cache_time,
            "private": is_personal,
        }
        if next_offset:
            req["next_offset"] = next_offset
        await self._rpc(req)

    async def edit_inline_message(self, msg_id: "InlineMessageId | tuple[int, bytes] | dict",
                                   new_text: str, reply_markup=None,
                                   no_webpage: bool = True) -> bool:
        """Edit the text of a message that was sent through this bot in inline mode.

        `msg_id` identifies the inline message, usually the `InlineMessageId` from a
        chosen inline result or a callback query. `new_text` replaces the text, and
        `reply_markup` replaces the keyboard when given. Returns True once the request
        has been accepted.
        """
        req: dict = {
            "_": "messages.editInlineBotMessage",
            "id": _inline_message_id_to_tl(msg_id),
            "message": new_text,
        }
        if no_webpage:
            req["no_webpage"] = True
        if reply_markup is not None:
            req["reply_markup"] = _markup_to_dict(reply_markup)
        await self._rpc(req)
        return True

    async def open_mini_app(self, peer: Peer, app_type: str = "main", app_value: str = "") -> str:
        """Request a mini app web view from the bot in `peer` and return its URL.

        `app_type` and `app_value` are accepted but not used. The request is always
        made for the bot's main mini app.
        """
        input_peer = await self._resolve_peer(peer)
        result = await self._rpc({
            "_": "messages.requestWebView",
            "peer": input_peer,
            "bot": input_peer,
            "platform": "android",
        })
        return result.get("url", "") if isinstance(result, dict) else ""

    async def get_game_high_scores(self, peer: Peer, msg_id: int, user_id: int) -> list[tuple[int, int, int]]:
        """Return the high scores of a game message.

        `peer` and `msg_id` identify the game message, and the scores are listed around
        `user_id`. Each entry is a `(position, user_id, score)` tuple.
        """
        input_peer = await self._resolve_peer(peer)
        ah = self._peer_cache.get_user(user_id) or 0
        result = await self._rpc({
            "_": "messages.getGameHighScores",
            "peer": input_peer,
            "id": msg_id,
            "user_id": {"_": "inputUser", "user_id": user_id, "access_hash": ah},
        })
        scores = result.get("scores", []) if isinstance(result, dict) else []
        return [(s.get("pos", 0), s.get("user_id", 0), s.get("score", 0)) for s in scores]

    async def send_invoice(self, peer: Peer, title: str, description: str, payload: str,
                           currency: str, prices: list[tuple[str, int]],
                           photo_url: str | None = None, need_name: bool = False,
                           need_phone: bool = False, need_email: bool = False,
                           need_shipping_address: bool = False, is_flexible: bool = False,
                           test: bool = False) -> Message:
        """Send an invoice message and return it as a `Message`.

        `title` and `description` are shown on the invoice. `payload` is a string for
        your own use that is passed back to you with payment updates and is not shown to
        the user. `currency` is the currency code and `prices` is a list of
        `(label, amount)` tuples, with the amount in the smallest unit of the currency.
        `photo_url` adds a picture.

        `need_name`, `need_phone`, `need_email` and `need_shipping_address` ask the
        user for those details at checkout, `is_flexible` makes the final price depend
        on the shipping method, and `test` marks the invoice as a test invoice. The
        invoice is sent with an empty provider and no provider data.
        """
        input_peer = await self._resolve_peer(peer)
        invoice: dict = {
            "_": "invoice",
            "currency": currency,
            "prices": [{"_": "labeledPrice", "label": l, "amount": a} for l, a in prices],
            "test": test,
            "name_requested": need_name,
            "phone_requested": need_phone,
            "email_requested": need_email,
            "shipping_address_requested": need_shipping_address,
            "flexible": is_flexible,
        }
        media: dict = {
            "_": "inputMediaInvoice",
            "title": title,
            "description": description,
            "invoice": invoice,
            "payload": payload.encode(),
            "provider": "",
            "provider_data": {"_": "dataJSON", "data": "{}"},
        }
        if photo_url:
            media["photo"] = {"_": "inputWebDocument", "url": photo_url, "size": 0, "mime_type": "image/jpeg", "attributes": []}
        resp = await self._rpc({
            "_": "messages.sendMedia",
            "peer": input_peer,
            "media": media,
            "message": "",
            "random_id": _rand_i64(),
        })
        return self._extract_sent_message(resp, peer_id=input_peer)
