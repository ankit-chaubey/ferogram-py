## 0.5.9 (01-01-2027)

### Changed
- Layer 239 (from 237), for both `schema/api.tl` and the Rust side.
- ferogram crates 0.7.0, pinned to git rev `dd1f242` because the crates.io release is still on layer 237.
- Constructor IDs changed for `message`, `updateChannelTooLong`, `messages.sendMedia`, `messages.editMessage`, `contacts.block`, `fragment.collectibleInfo` and others. Check raw calls that build or read them.

## 0.5.8 (20-12-2026)

### Added
- `iter_download()` streams a `Message`, `Photo` or `Document` as `bytes` chunks, from any offset and for any length, without writing it to disk.
- `Message.click()` presses a button by position, text or data, and `Message.copy()` sends a message again without the "Forwarded from" header.
- `request_callback_answer()` presses a callback button and returns the bot's `CallbackAnswer`.
- `get_inline_bot_results()` queries a bot in inline mode and returns `InlineResults`, and `send_inline_bot_result()` sends one of the results. `InlineResults.send()` does both steps from the result list.
- `send_file()` sends a path, a URL, `bytes`, a binary file object, or a `Message`, `Photo` or `Document` you already have. Pass a list to send an album. The type is picked from the content, and `force_document`, `voice_note`, `video_note`, `animation`, `spoiler`, `ttl`, `thumb`, `duration`, `width` and `height` change how it goes out.
- `send_location()` sends a location, a venue or a live location, and `send_contact()` sends a contact.
- `Message.reply_file()`.
- All media sends take `reply_markup`, `silent`, `schedule_date`, `send_as`, `noforwards`, `background` and `clear_draft`. `reply_to` accepts a `Message` as well as an ID, here and in `send_message()`.
- Peers can be given as `t.me` links (chat, message and `t.me/c/` links), `tg://resolve` and `tg://user` links, and phone numbers. Resolved usernames are remembered for ten minutes.
- `get_entity()` returns a `User` or `Chat` for any peer, and takes a list.
- `iter_messages()` takes `search`, `from_user`, `filter`, `reply_to`, `reverse`, `ids`, `offset_date`, `min_id` and `max_id`. `search_messages()` passes them on, and `search_global()` takes `filter`.
- `iter_participants()`, a `search` argument on `get_participants()`, the `"banned"` filter, member listing for basic groups, and `get_chat_member()`.
- `download_media()`, `iter_download()` and `Message.download()` take a photo size letter such as `quality="m"`, and a video height such as `quality=720` or `"720p"`, next to `"original"`, `"highest"` and `"lowest"`. `quality="lowest"` now downloads the smallest photo size instead of always the largest.
- `thumb=` downloads the thumbnail of a file, video or audio: `True`, `"highest"`, `"lowest"` or a size letter.
- `available_thumbs()` lists the thumbnails of a document, and `available_qualities()` now lists photo sizes as well as video variants.


### Changed
- `edit_message()`, `send_dice()`, `send_poll()` and `send_to_self()` return the `Message`, and `forward_messages()` returns the new messages as a list. They used to return `None`. `Message.edit()` and `Message.forward_to()` return them too. `send_dice()` and `send_poll()` also take `reply_to`, `reply_markup`, `silent` and the other send options.
- The first argument after the peer in `send_photo()`, `send_video()`, `send_document()`, `send_audio()`, `send_voice()` and `send_sticker()` is now called `file`, not `path`. Pass it by position or update keyword calls.
- `send_audio()` and `send_video()` detect the MIME type of the file. They used to force `audio/mpeg` and `video/mp4`.

### Fixed
- `get_chat()` raised `AttributeError` for a user. It returns a `Chat` built from the user now.
- `send_document()` sets `force_file`, so an image sent as a document stays a file.
- Plain raw names that exist in several namespaces, such as `raw.functions.CheckUsername`, raise `AttributeError` and list the namespaces. They used to silently pick one. For types the plain name now means the type without a namespace, so `raw.types.Photo` is the ordinary `Photo` and no longer `photos.Photo`.
- `invoke()`, `app(request)` and `app.raw.*` raise typed `RpcError` subclasses and follow data center migrations. They used to raise a plain `RuntimeError` and skip the migration retry.

### Deprecated
- `resilient_connect` on `Client` has no effect and warns with `DeprecationWarning`. It will be removed.
- `delete_message()` and `delete_messages()` without `peer` warn with `FutureWarning`. The IDs are then read as private chat or basic group message IDs, so a channel message ID can delete an unrelated message. `peer` will become required.

## 0.5.7 (18-12-2026)

### Removed
- `FEATURES.md`. The docs are at https://ferogram.readthedocs.io/en/latest/ and the README links there.

### Fixed
- `send_chat_action` accepts `"record_round"` and `"upload_round"`, the values of `ChatAction.RECORD_ROUND` and `UPLOAD_ROUND`. They used to be sent as an invalid TL type. `"record_video_note"` and `"upload_video_note"` still work.
- `filters.bot` and `filters.no_bot` read `message.from_user.is_bot`. They used `message.sender`, which `Message` does not have, so `bot` never matched and `no_bot` always did.
- `start()` calls `get_me()`, so `filters.command` ignores commands addressed to other bots (`/start@otherbot`) without a manual `get_me()` call.

## 0.5.6 (18-12-2026)

### Changed
- Layer 237 (from 236) and the published ferogram crates 0.6.9 from crates.io (was a git rev, commit fac3510). The Rust side and `schema/api.tl` are on the same layer.
- `feed.feedMessages` and `feed.feedMessagesNotModified` carry the new `settings` field (`FeedSettings`), so their constructor IDs changed. `feed.getFeed` changed too. Check any raw call or handler that builds or reads them.
- `authorization` has the new `sim_bind_primary` flag.

### Added
- CDN downloads, opt-in: `download_media(peer, msg_id, path, cdn=True)` and `message.download(path, cdn=True)`. The file is requested with `cdn_supported`. If Telegram redirects to a CDN DC, the parts come from `upload.getCdnFile`, are decrypted (AES-256-CTR) and are checked against their SHA-256 part hashes before they are written. `cdnFileReuploadNeeded` and missing hashes are answered on the main DC, and an expired CDN token sends the download back to the main DC at the current offset. If Telegram does not redirect, the download simply continues from the main DC. It mirrors `Client::download_file_cdn` in the Rust core. The default download path is unchanged and still never sets `cdn_supported`.
- `send_audio(..., title=, performer=, duration=, thumb=)`. With the optional `mutagen` package (`pip install ferogram[meta]`) missing values are read from the file tags. Values you pass always win, and without mutagen nothing is added. `send_document` takes `attributes=` and `thumb=`.
- Native `CdnConnection` (CDN DH handshake signed with the `help.getCdnConfig` keys, `rpc_call`) and `cdn_decrypt(data, key, iv, offset)` in `_ferogram`.
- SIM binding: `account.requestSimBind`, `confirmSimBind`, `requestSimBindOutbound`, `confirmSimBindOutbound`, `getSimBindState`, `reportSimState`, `reportSimBindDiagnostics`, the `account.simBindState` and `account.simBindChallenge` types, the `inputSimInfo` and `inputSimBindDiagnostic*` types, and the `updateSimBindState` update.
- Feed: `feed.getSettings`, `setSelectedTab`, `setExpandedView`, `setForYouSettings`, `translatePosts`, `getHiddenChannels`, `setChannelHidden`, the `feedSettings` and `feedSourcesSettings` types, `inputFeedPost`, `inputFeedPostText`, `feed.hiddenChannel(s)`, and the `updateForYouSettings` update.

---

## 0.5.5b8 (09-12-2026)

A breaking release: the friendly API no longer hands out TL data. Types, updates and method results are typed objects, and the original TL object stays available as `.raw`. See "Migrating from 0.5.5b7" at the end of this section.

### Breaking
- `Message`: `peer_id` is replaced by `chat_id`, `reply_to_msg_id` by `reply_to_message_id`, `media` is a typed `Photo`, `Document`, `Video`, `Audio`, `Voice` or `Sticker` (or `None`), and `entities` is a list of `MessageEntity`. `_raw` is now `raw` on every type.
- `Chat.id` uses the same ids as `Message.chat_id` and every method, so it can be passed back as a peer. `Chat` has a `type` (`ChatType`) and also covers private chats. `Dialog` has `chat` and `title` in place of `peer`.
- Updates derive from `Update` and keep the original object in `.raw`. Chat ids use the `Message.chat_id` form (`MessageDeletion`, `JoinRequest`, `ParticipantUpdate`, `ChatBoost` and `MessageReaction` have `chat_id` instead of `channel_id` or `peer`). `UserStatus.status`, `ParticipantUpdate.action` and the `ChatAction` of `ChatActionUpdate` (was the `ChatAction` update) are enums. `MessageReaction` has `message_id`, `actor_id` and emoji strings. `CallbackQuery.inline_message_id` is an `InlineMessageId`, `InlineQuery` has `chat_type` and `location`, `ShippingQuery.shipping_address` is a `ShippingAddress`.
- The read methods return typed objects:
  - `User`: `get_me`, `get_user`, `get_users_by_id`, `get_contacts`. `UserFull`: `get_user_full`. `Dialog`: `get_dialogs`.
  - `Message` (bound to the client): `get_message`, `get_messages_by_id`, `get_message_history`, `search_messages`, `search_global`, `get_pinned_message`, `get_scheduled_messages`, `get_reply_to_message`, `get_discussion_message`.
  - `ChatMember` (with `user` and `status`): `get_chat_administrators`, `get_participants`, `get_participants_filtered`.
  - `SentCode` (`request_login_code`, `resend_code`), `PasswordInfo` (`sign_in`), `Authorization` (`get_authorizations`).
  - `Chat`: `create_group`, `create_channel`, `migrate_chat`, `join_chat`, `join_invite_link`, `get_common_chats`. `ForumTopic`, `BroadcastStats`, `MegagroupStats`, `NotifySettings`, `BotInfo`, `PollResults` for `get_forum_topics`, the stats methods, `get_notify_settings`, `get_bot_info`, `get_poll_results`.
  - `Message`: `send_invoice`, `send_rich_message`. A URL string: `open_mini_app`.
  - Still raw on purpose: `invoke`, `resolve` (the InputPeer), `upload_file` (the inputFile to pass to raw calls), `get_rich_message`.
- `upload_with_progress` and `download_with_progress` are gone: `upload_file` and `download_media` take `on_progress=` and `handle=`. `poll_results` is removed (same as `get_poll_results`).
- `ParseMode` is an enum. Strings still work, but an unknown mode raises `ValueError` instead of being ignored.
- Filters: `participant_status` is now `participant_action`, `vote_position` is now `poll_option`, `constructor` is removed.
- `ferogram.client` only exports its public names. Private helpers moved to `ferogram._internal`, `ferogram._wire` and `ferogram._inline`.

### Added
- Layer 236 (from 234) and the ferogram v0.6.8 crates. New raw types and methods: bot profile widgets (`bots.setBotSettings` and the `getProfileWidget*`, `editProfileWidget*` methods, `updateBotProfileWidget*`), the `feed.*` namespace, wallet staking, `messages.reportFeedEvents`, `messages.reportNotSpam`, `messages.getVoipModels`, `channels.editChannelNews`, `payments.getResaleStarGiftsMerged`, and the optional `for_news` flag on `channels.joinChannel`.
- Filters are `Filter` objects that combine with `&`, `|` and `~`, can be async, and plain callables still work. `filters.create(fn)` builds custom ones. New `video`, `audio`, `voice` and `sticker` filters.
- `Message`: `chat`, `from_user`, `caption`, `args` (the text after the command), `has_media`, `photo`, `document`, `video`, `audio`, `voice`, `sticker` and `download(path, on_progress=..., handle=..., quality=...)`. The client keeps a bounded cache of the users and chats it sees to fill `chat` and `from_user`.
- `Peer` (`int | str | User | Chat`) is accepted by every method. String enums print as their value, so `f"{chat.type}"` gives `private`.
- Error classes under `RpcError`: `BadRequest`, `Unauthorized`, `Forbidden`, `NotAcceptable`, `ServerError`, and specific ones such as `PeerIdInvalid`, `MessageNotModified` and `UserIsBlocked` in `ferogram.errors`. `retry_flood(call)` retries on `FloodWait`.
- All examples are rewritten against the new API, and `examples/transfer.py` is new.

### Fixed
- `get_message` and `get_messages_by_id` always used `channels.getMessages`, which only works for channels. Private chats and basic groups now use `messages.getMessages`, which also fixes `download_media`, `Message.download` and `Message.get_reply_message` there.
- Several filters read attributes that the messages and updates never had, so they never matched: `photo`, `document`, `participant_status`, `status`, `reaction`, `update_type`. `PollVote.options` was always empty.
- `build.rs` silently skipped the TL code generation for abi3 builds that had no configured Python interpreter. It now falls back to `python3`, `python` or `py`.

### Internal
- `python/ferogram/raw/generated/` is no longer committed. `build.rs` generates it for `maturin develop` and wheels, `make codegen` does it by hand, and `tests/conftest.py` generates it when it is missing.
- The Rust crates are pinned to ferogram commit d3016de (release v0.6.8).
- Every hand-written file in `python/ferogram` is at most 300 lines: `client`, `methods/media`, `methods/messages`, `types`, `updates`, `filters`, `rich` and `raw/tl` are packages, and `raw/proxy.py`, `_internal.py`, `transfer.py` and `methods/chats.py` gave new modules. Imports of the public names are unchanged.

### Migrating from 0.5.5b7

| Before | Now |
|---|---|
| `message.peer_id["user_id"]` | `message.chat_id`, or `message.chat` |
| `message.media["_"] == "messageMediaPhoto"` | `message.photo is not None` |
| `message.entities[0]["offset"]` | `message.entities[0].offset` |
| `message.reply_to_msg_id` | `message.reply_to_message_id` |
| `message._raw`, `chat._raw`, `update._raw` | `.raw` |
| `me["first_name"]` from `get_me()` | `me.first_name` |
| `event.channel_id` on deletions and joins | `event.chat_id` |
| `await app.download_with_progress(...)` | `await app.download_media(..., on_progress=cb)` |
| `participant_status("joined")` | `participant_action("joined")` |
| `parse_mode="md"` | still works, or `ParseMode.MARKDOWN` |

## 0.5.5b7 (24-11-2026)

### Changed
- Layer upgrade to 234 (from 233). `schema/api.tl` and `python/ferogram/raw/generated/` regenerated from the schema in ferogram rev 4d4b69a.
- Rust dependencies (`ferogram-mtsender`, `ferogram-session`, `ferogram-connect`, `ferogram-tl-types`, `ferogram-crypto`, `ferogram-msgbox`) are pinned to ferogram git revision 4d4b69a, which is built on layer 234. They move back to crates.io once the next ferogram release is published.
- `messages.getForumTopics` takes the optional `icon_emoji_id` and `closed` filters. `messages.dialogs`, `messages.dialogsSlice`, `messages.peerDialogs` and the `updates` difference types carry an optional `topics` list. New raw types cover onchain star gift offers and sales, AI compose styles, transcription models and bot invites.
- `updateChannelTooLong` has a new constructor id and the optional `last_msg_id` and `last_msg_date` fields. The message box in the extension uses the new id through ferogram.
- Fixed the clippy lints that newer Rust reports in `src/connection.rs`. The Python method name `DcConnection.into_pipelined_sender()` is unchanged.
- Minimum Python is now 3.10 (`requires-python = ">=3.10"`); Python 3.9 support is dropped. Wheels are built for the stable ABI as `cp310-abi3` (`pyo3/abi3-py310`) and work on Python 3.10 through 3.15.
- CI runs the unit tests and the wheel smoke test on Python 3.10, 3.11, 3.12, 3.13, 3.14 and 3.15.
- Releases no longer need a tag push. The `Publish to PyPI` workflow can also be started by hand (`workflow_dispatch`) with `job=all` and `publish=true` from `main` or a `v*` tag. The version-not-on-PyPI check, the distribution check, attestations and the provenance check run the same way for both.

## 0.5.5 (16-11-2026)

### Changed
- Layer upgrade to 233 (from 228). `schema/api.tl` and `python/ferogram/raw/generated/` regenerated from the schema in ferogram v0.6.7.
- Keyboards follow the layer 229 schema split: inline buttons are now `keyboardInlineButton` with an `inlineButtonType*` payload, reply buttons are `keyboardButton` with a `buttonType*` payload, and inline rows use `keyboardInlineButtonRow`.
- Rust dependencies (`ferogram-mtsender`, `ferogram-session`, `ferogram-connect`, `ferogram-tl-types`, `ferogram-crypto`, `ferogram-msgbox`) now come from crates.io at 0.6.7, which is built on layer 233, instead of a pinned git revision. `Cargo.lock` has no git sources left.
- `toggle_forum()` takes a new `sidebar` argument (default `False`). Layer 233 made `sidebar` a required field of `channels.toggleForum`.
- Repository layout: the Python package moved to `python/ferogram/` (maturin `python-source`), the TL schema to `schema/api.tl`, and the code generator to `tools/codegen.py`, so neither ships in the wheel. Import paths are unchanged.
- `client.py` is split by domain. `Client` is now composed of method groups in `ferogram/methods/` (`auth`, `users`, `messages`, `dialogs`, `chats`, `participants`, `invites`, `media`, `bots`); shared helpers moved to `ferogram/_internal.py` and `ferogram/transfer.py`. Every name that was importable from `ferogram.client` still is, and no method body changed.
- Tests moved to `tests/unit/` and now run under one `pytest` invocation. A stub stands in for the Rust extension when it is not built.
- `pyproject.toml` gained the `dev` extra (`make test` referenced it but it did not exist) plus pytest and ruff settings. `make clean` no longer deletes the committed generated code.
- Release workflow: the Android (Termux) wheels are now linked to `libpython3.so`, and the build fails if that entry or the Termux rpath is missing from the extension.
- GitHub Actions: `checkout`, `setup-python`, `upload-artifact` and `download-artifact` moved to Node 24 releases, and every Ubuntu job is pinned to `ubuntu-24.04` instead of `ubuntu-latest`.
- `check_release.py` compares the `Cargo.toml` version with the semver form of the `pyproject.toml` version (`0.5.5b2` becomes `0.5.5-beta.2`), so a pre-release no longer triggers a version mismatch warning.
- The provenance check after publishing no longer requires an environment name on the PyPI publisher record. It still checks the repository and workflow, and the attestation signatures are verified as before.

### Removed
- `InlineButton.mini_app_simple()`. Layer 229 only offers the simple web view for reply keyboards, so it moved to `ReplyButton.mini_app_simple(label, url)`.

### Fixed
- Android (Termux) wheels failed on import with `cannot locate symbol "_Py_NoneStruct"`. The extension had no libpython dependency, so the loader could not resolve the Python C API symbols.
- Docstrings of `join_chat()` and `_resolve_chat_invite_join_result()` no longer cite a layer number or describe the WebView result beyond what the schema shows.
- `filters.command(...)` raised `IndexError` on a message that was only the prefix (`/`).
- A peer passed into a field of another peer type (for example an `inputPeerChannel` for `channels.leaveChannel`'s `InputChannel`) was serialized with the peer's own constructor id. The serializer now rewrites `inputPeer*`, `inputUser*` and `inputChannel*` values to the constructor the field's declared type needs, for plain fields and `Vector<...>` fields. This covers every method that hands a resolved peer straight to a `channels.*` or `users.*` request.
- Requests built by hand no longer drift from the schema (all 15 known mismatches fixed):
  - Forum topics use `messages.getForumTopics`, `createForumTopic`, `editForumTopic` and `deleteTopicHistory` with a `peer`. `toggle_forum` sends a real `inputChannel` and gained a `tabs` argument (default `False`).
  - `transfer_chat_ownership` uses `messages.editChatCreator` and takes an optional `password`. Telegram requires the account's 2FA password for this call.
  - `answer_inline_query` and `answer_inline_query_articles` send `is_personal` as the `private` flag. `answer_inline_query` now works with `InlineArticle`, `InlinePhoto`, `InlineDocument` and short tuples (it used to fail on every dataclass). Photo and document results are URL based and sent with `inputBotInlineMessageMediaAuto`; this mapping is not yet verified against live Telegram.
  - `edit_inline_message` accepts the `inline_message_id` dict from inline updates and builds complete `inputBotInlineMessageID` / `inputBotInlineMessageID64` values (it used to omit `owner_id` and `access_hash`).
  - `send_poll` sends the required `hash`, now honours `shuffle_answers` and `hide_results_until_close`, ignores `multiple_choice` for quizzes, and sends `correct_answers` as indexes, not bytes (same as the Rust crate). `get_poll_results` forwards `poll_hash`. `get_poll_stats` uses the current `stats.getMessagePublicForwards` request.
- `true` flags passed as `False` were sent as set, in both the generated `to_bytes()` and the generic serializer. This made `unpin_dialog()` pin, `hide_join_request(approve=False)` approve, `get_dialogs()` exclude pinned chats, every callback button carry `requires_password`, `InlineButton.switch_elsewhere()` behave like `switch_inline()`, and `ReplyKeyboard` default flags (`resize`, `single_use`, `selective`, `persistent`) always on. `False` now means the flag is absent.

### Added
- Layer 233 types and functions in `ferogram.raw`: the widget types and `messages.*Widget*` requests, `messages.transcribeAudioFile`, `messages.getTranscriptionLangs`, and the `updateEditForumTopic` update. `user` gained `bot_forum_sidebar` and `channel` gained `forum_sidebar`.
- Test for the `sidebar` argument of `toggle_forum()`.
- Tests: `test_filters.py`, `test_types.py`, `test_updates.py`, `test_tl_primitives.py`, `test_public_api.py`, `test_schema_usage.py` (checks every hand-built TL dict against the schema), `test_method_requests.py` (requests built by the fixed methods) and `test_codegen_up_to_date.py` (fails if the generated code is stale).
- CI workflow `tests.yml` (ruff and pytest on Python 3.9, 3.12 and 3.13, plus clippy), `CONTRIBUTING.md`, `examples/README.md`, `.gitignore`.
- `tests/unit/test_keyboards.py`: checks every button kind against the schema and round-trips it through the serializer, without needing the Rust extension.

## 0.5.4 (01-08-2026)

> Recommend upgrading.

### Changed
- Dependencies (`ferogram-mtsender`, `ferogram-session`, `ferogram-connect`, `ferogram-tl-types`, `ferogram-crypto`, `ferogram-msgbox`) bumped to `0.6.5`, now pulled from crates.io instead of a pinned git commit.
- `Documentation` URL in `pyproject.toml` changed to `https://python.ferogram.dev`.
- Promoted out of beta: `0.5.3b2` → `0.5.4`.

### Fixed
- `stop()` no longer signs out on shutdown, preserving sessions.
- `MessageBox` state seeding and startup race conditions.

### Added
- Update state (pts/qts/date) is now persisted and restored, enabling catch-up.
- `catch_up` wired through the client startup flow.
- Improved logging for restored peer cache.

## 0.5.3 (2026-07-25)

- Added `Chat.is_community` and `Dialog.community_id`/`Dialog.is_community` for community support.
- `get_dialogs()` and `get_pinned_dialogs()` now handle `dialogCommunity` via `community_id` instead of assuming a `peer` field is present.
- Peer cache now tracks communities separately from channels instead of collapsing them together. `chatEmpty` is no longer cached as a basic chat, and a stored non-zero access hash can no longer get overwritten by a zero one.
- `serialize_object` now dispatches to the generated `to_bytes()` implementation before falling back to generic field serialization, about 1.7x faster. Output verified byte-identical across all 2,437 constructors in the schema.
- Fixed a TL codegen bug where a constructor's `flags:#` word was assumed to always be first on the wire and hoisted to the front of `from_bytes()`/`to_bytes()` unconditionally. `poll#966e2dbf`, `wallPaper#a437c3ed`, and `wallPaperNoFile#e0804116` declare `id:long` before `flags:#`, so those fields got read and written swapped, producing a garbage flags word and eventually overrunning the buffer. This was the root cause of the corruption seen in `updates.getDifference`. Codegen now tracks each flag marker's real position in the schema instead of assuming it comes first.
- Fixed a related codegen bug: `exportedChatlistInvite` and `stories.allStoriesNotModified` declare `flags:#` with no field gated on it. Codegen treated "no field uses this flag group" as "no flags word on the wire" and silently dropped 4 bytes, misaligning every field after it. Flag group presence is now determined from declared markers, not field usage.
- `ferogram/raw/tl.py`'s runtime fallback interpreter (`_read_value`/`serialize_object`) had the same "flags always first" bug. Fixed to read and write each flag group at its correct wire position.
- Regenerated all 1,642 generated types and 795 functions from `api.tl`. `tests/test_tl_roundtrip.py` (4,874 constructor x optional-field combinations) now passes.
- Fixed `join_chat()` and `join_invite_link()` assuming a bare `Updates` response, breaking on `messages.ChatInviteJoinResult`. The `Ok` variant now resolves and caches the joined peer; the `WebView` variant returns `None` since it needs an interactive bot flow that isn't supported yet.
- Fixed `promote_participant(rights=...)` merging requested rights into a fixed base set instead of replacing it, so limited admin permissions could never actually be granted. It now replaces the requested rights as intended.
- Fixed `send_message()`, `edit_message()`, and `forward_messages()` ignoring caller-supplied values for `no_webpage`, `silent`, `schedule_date`, and `send_as` in favor of hardcoded defaults. These are now respected.
- Fixed `send_invoice(test=...)`, `add_contact(add_phone_privacy_exception=...)`, and `get_blocked_users(my_stories_from=...)` ignoring the supplied value and always sending a hardcoded default.

## 0.5.2 (2026-07-17)

- Added `Client.get_chat_photos(peer, limit)`: photo/avatar history for groups and channels (`get_profile_photos` only ever worked for users). Current photo comes from the chat's full info, so it survives message deletion; older photos come from `messageActionChatEditPhoto` search history.
- Added fast re-auth support: `sign_out()` captures a `future_auth_token` when Telegram returns one and persists it via a new `DcConnection.get_future_auth_token`/`set_future_auth_token` pair (rides along in the existing session blob, no new session format code needed here). `request_login_code()` replays it automatically, so a returning session can skip code entry entirely (`auth.sentCodeSuccess`).
- MTProto handshake fix upstream (dc-tagged `p_q_inner_data` was being rejected by Telegram with RPC 444 outside DC2), pulled in transitively via `ferogram-mtsender`.
- Layer Upgrade to 228
## 0.5.1 (2026-06-29)

## What's Changed

### Message API Improvements

- `Message.reply()` now creates a proper quoted reply using `reply_to=self.id`.
- Added `Message.respond()` for sending messages to the same chat without replying.
- Added `pin()`, `forward_to()`, `get_sender()`, `get_chat()`, and `get_reply_message()` helpers.
- Added `reply_photo()` and `reply_document()` convenience methods.
- Improved `delete()` to correctly handle channels and supergroups.

### Client Enhancements

- Added `reply_to` support to `send_message()`, `send_photo()`, and `send_document()`.
- Added `Client.get_user()` and `Client.get_chat()` helpers.
- `edit_message()` now accepts `reply_markup`.
- `pin_message()` now supports a `notify` parameter.
- Improved `delete_messages_in()` for channel-aware message deletion.
- Improved sent message extraction fallback behavior with warning logging and preserved context.

### Update Improvements

- Added convenience methods to `CallbackQuery`:
  - `respond()`
  - `reply()`
  - `edit_message_text()`
  - `get_sender()`

- Added convenience methods to `InlineQuery`:
  - `answer()`
  - `get_sender()`

- Added sender/entity helpers for additional update types, including:
  - `InlineSend`
  - `UserStatus`
  - `ChatAction`
  - `JoinRequest`
  - `ParticipantUpdate`
  - `MessageReaction`
  - `ChatBoost`
  - `ShippingQuery`
  - `PreCheckoutQuery`

### Dispatch Improvements

- `_dispatch()` now binds `_client` for all update types.
- Added `_client` support to remaining update wrappers, including `RawUpdate`.
- Improved sent message extraction fallback handling.

## 0.5.0 (2026-06-28)

### Architecture

The Rust dependency has changed from the monolithic `ferogram` crate to five focused crates from the ferogram core:

- `ferogram-mtsender` - MTProto sender, message framing, and acknowledgement
- `ferogram-session` - session storage (file, sqlite, libsql, memory, string)
- `ferogram-connect` - TCP/TLS transport and DC routing
- `ferogram-tl-types` - generated TL type definitions
- `ferogram-crypto` - AES-IGE, Diffie-Hellman, and SHA helpers

These five crates form the battle-tested lower layer of ferogram. They change rarely and are stable across minor versions. All high-level logic (message parsing, update dispatch, peer resolution, serialization, deserialization) now lives in Python. This split means the compiled extension is smaller and faster to build, and Python-side behaviour can be updated without recompiling the Rust extension.

The compiled extension now uses `abi3-py39` (was `abi3-py313`), so a single wheel runs on Python 3.9 and later.

### Added

- **`TransferHandle`** - pause, resume, and cancel any upload or download in flight. Create a `TransferHandle`, pass it to `upload_with_progress` or `download_with_progress`, then call `.pause()`, `.resume()`, or `.cancel()` from any coroutine. `.progress()` returns a dict with `done`, `total`, `elapsed_ms`, `percent`, `speed_bps`, `eta_secs`, `speed_human`, and `bytes_human`.
- **`TransferCancelled` exception** - raised when a `TransferHandle` is cancelled mid-transfer.
- **`keyboards` module** - `InlineKeyboard`, `InlineButton`, `ReplyKeyboard`, `ReplyButton`, `RemoveKeyboard`, and `ForceReply` are now pure Python and importable from `ferogram` directly.
- **`types` module** - all entity types (`User`, `Message`, `Chat`, `Dialog`, `ChatMember`, `UserFull`, `Authorization`, `ForumTopic`, `BotInfo`, `InviteLinkMember`, `ReadParticipant`, `AdminLogEvent`, `StickerSetInfo`, `BroadcastStats`, `MegagroupStats`, `NotifySettings`) moved from Rust to Python dataclasses. The public API is identical.
- **`updates` module** - update wrapper types (`NewMessage`, `EditedMessage`, `MessageDeletion`, `CallbackQuery`, `InlineQuery`, `InlineSend`, `UserStatus`, `ParticipantUpdate`, `JoinRequest`, `MessageReaction`, `PollVote`, `BotStopped`, `ShippingQuery`, `PreCheckoutQuery`, `ChatBoost`, `RawUpdate`) moved from Rust to Python dataclasses.
- **`rich` module** - `send_rich_message`, `edit_rich_message`, `send_rich_message_draft`, and `get_rich_message` via a `_RichMixin`. Supports Telegram rich text blocks including headers, tables, collages, task lists, footnotes, math, time stamps, and custom emoji via Markdown or HTML input.
- **Automatic TL codegen at build time** - `build.rs` now runs `ferogram/raw/codegen.py` during `maturin develop` / `pip install .`. Set `FEROGRAM_SKIP_CODEGEN=1` to skip if you only changed Rust. The codegen uses the same Python interpreter maturin selected.
- **`DcConnection` and `srp_calculate`** exposed from the Rust extension for use by the pure-Python `Client` class.
- **`LAYER` constant** exported from `ferogram.raw.generated._tl_schema` and used automatically in `invokeWithLayer` wrappers.
- **`all_updates` filter** - replaces the old `all` filter (which shadowed the built-in).
- **`filters` improvements** - all filters now unwrap `NewMessage` / `EditedMessage` wrapper objects before inspecting the inner `Message`. Previously filters broke when the dispatcher passed wrapper objects instead of bare messages.

### Changed

- `Message`, `User`, `Chat`, and all entity types are now Python dataclasses instead of PyO3 structs. They serialize to / from the TL dict representation in Python. No change to the public API.
- `CallbackQuery`, `InlineQuery`, and all update types are now Python dataclasses.
- `InlineKeyboard`, `ReplyKeyboard`, and related keyboard builders are now pure Python (`ferogram/keyboards.py`). Previously they were Rust structs.
- Filters rewritten to correctly unwrap update wrapper objects. `reply` filter now checks `reply_to_msg_id`; `forwarded` checks `forward_from_id`; `media` checks the `media` field directly.
- `codegen.py` doubled in size (321 to 691 lines): now generates specialized `to_bytes()` methods using `struct.pack` inline and a CID-dispatch `from_bytes()` router, producing faster serialization and deserialization than the previous schema-dict approach.
- `ferogram-py` version bump to 0.5.0. Core crates pinned to `ferogram-*` 0.6.3.

### Removed

- Direct dependency on the monolithic `ferogram` crate. The five focused crates replace it.
- `hex` crate dependency (was `0.4`, now unused).
- `all` filter removed and replaced with `all_updates` to avoid shadowing Python's built-in `all`.


## 0.4.1 (2026-06-03)

Patch release. No API changes. Identical to 0.4.0 except for dependency pins and minor internal fixes.


## 0.4.0 (2026-06-01)

### Added

- **Session backends** - `FileSession`, `MemorySession`, `StringSession`, `SqliteSession`, `LibSqlSession`, and `CustomSession` are now first-class types importable from `ferogram`. Pass any of them as the `session` argument to `Client`. Plain string names still work as before.
  - `SqliteSession("name")` stores the session in a SQLite database.
  - `MemorySession()` keeps the session in memory only; nothing is written to disk.
  - `StringSession("AQA...")` resumes from a base64 string, useful for serverless or env-var based deployments.
  - `LibSqlSession.local/remote/replica/memory(...)` targets a local file, remote Turso database, embedded replica, or in-memory libSQL database.
  - `CustomSession(obj)` wraps any Python object implementing `save(bytes)`, `load() -> bytes | None`, and `delete()`.
- **`channel_kind()` on Message** - `await msg.channel_kind()` returns `"megagroup"`, `"broadcast"`, `"gigagroup"`, or `None`. Uses the peer cache; no RPC.
- **`is_megagroup()` on Message** - `await msg.is_megagroup()` returns `True` for supergroups.
- **`is_broadcast()` on Message** - `await msg.is_broadcast()` returns `True` for broadcast channels.
- **`StopPropagation` and `ContinuePropagation`** - two exceptions exported from `ferogram` to control handler dispatch. `StopPropagation` stops all further group processing. `ContinuePropagation` skips the current handler and continues to the next match in the same group.
- **Handler groups** - all `on_*` decorators now accept `group: int = 0`. Handlers run in ascending group order; lower group numbers run first.
- **`add_handler` / `remove_handler`** - register and deregister handlers at runtime without decorators.
- **Worker pool** - a fixed pool of `workers` coroutines (default 4) now dispatches updates from a bounded `asyncio.Queue`. Replaces the old unbounded `asyncio.create_task` approach. Provides natural backpressure under load.
- **`workers` kwarg on `Client`** - controls pool size.
- **`parse_mode` kwarg on `Client`** - sets a global default parse mode applied to every `send_message` call that does not pass its own `parse_mode`.
- **`flood_sleep_threshold` kwarg on `Client`** - maps to the `AutoSleep` retry policy in the Rust core. Flood waits under this value are slept through automatically; waits above it are raised as exceptions.
- **`download_with_progress(peer, msg_id, path, on_progress)`** - download media with a progress callback `on_progress(done, total)`.
- **`upload_with_progress(path, on_progress)`** - upload a file with a progress callback. Returns a handle string accepted by `send_file`.
- **ferogram 0.6.0 as core dependency** - includes `Client.channel_kind_of(channel_id)` which backs the new `Message` methods above.

### Changed

- `no_webpage` now defaults to `True` in `send_message` and `edit_message`.
- `upload_file(data, name, mime)` replaced by `upload(Cursor(data), name)` internally; no change to the Python API.
- Session resolution order is now `session_string > session object`. `in_memory=True` is deprecated in favor of `MemorySession()`.
- Handler storage changed from `list` to `dict[group, list]`; dispatch now iterates groups in sorted order.
- `_resolve_pm` is now used internally to merge per-call and global `parse_mode`.

### Fixed

- `channel_kind`, `is_megagroup`, `is_broadcast` on `Message` no longer call `get_chat_full` (an RPC) on every invocation. They read from the peer cache via `Client.channel_kind_of`.
- Unnecessary `as i64` casts removed from `message.rs`.
- Nested `if let` blocks collapsed to `if let ... && ...`.
- `match ... { Some(m) => m, None => return None }` replaced with `as_ref()?`.


## 0.3.0 (2026-05-16)

### ferogram core upgraded to 0.5.0

The Rust dependency is now ferogram 0.5.0.

### send_poll: full PollBuilder kwargs exposed

`send_poll` now accepts all options the Rust `PollBuilder` supports: `public_voters`,
`shuffle_answers`, `hide_results_until_close`, `close_period`, `close_date`, and `solution`.
Previously only `quiz`, `correct_index`, and `multiple_choice` were wired through.

### edit_chat_default_banned_rights: send_reactions added

The `restrictions` dict now accepts `"send_reactions"` as a key. Mirrors the new
`send_reactions` field on `BannedRightsBuilder` added in ferogram 0.5.0.

### poll_results method

`poll_results(peer, msg_id)` is now the canonical way to fetch poll stats. Returns
the votes graph as a JSON string. The old `get_poll_results(peer, msg_id, poll_hash)`
is kept for backward compat but is deprecated; the `poll_hash` parameter is ignored
because ferogram 0.5.0 dropped the underlying API call it relied on.


## 0.2.3 (2026-05-14)

### Client Builder

Added 20 new kwargs to `Client(...)` so you can configure everything at construction time instead of touching internals.

Network options: `proxy` (SOCKS5 or MTProxy t.me link), `allow_ipv6`, `dc_addr`, `probe_transport`, `resilient_connect`.

Session backend: `session_string` and `in_memory` as alternatives to the default session file. Priority is `in_memory > session_string > file`.

Update handling: `catch_up`, `pfs`, `update_queue_capacity`, `update_overflow` (`"drop_oldest"` or `"drop_newest"`), `low_memory_mode`.

InitConnection identity: `device`, `system_version`, `app_version`, `lang_code`, `system_lang_code`, `lang_pack`.

Experimental: `allow_missing_channel_hash`, `auto_resolve_peers`.

### Inline Bots

`InlineArticle`, `InlinePhoto`, and `InlineDocument` now expose all their fields. Previously only the 3 required fields worked. New fields: `description`, `url`, `thumb_url`, `reply_markup` on articles; `photo_url`, `photo_width`, `photo_height`, `thumb_url`, `mime_type`, `reply_markup` on photos; `document_url`, `mime_type`, `description`, `thumb_url`, `reply_markup` on documents.

`answer_inline_query` now accepts `next_offset` for pagination and `switch_pm` to show a "go to PM" button in the results list.

`answer_inline_query_articles` is now accessible from Python. Takes a plain list of `(id, title, text)` tuples and supports `next_offset`.

`edit_inline_message` now accepts `reply_markup` so you can attach or update a keyboard when editing.

`InlineSend` now exposes `msg_id_bytes` and `msg_id_dc` so you can build an `InlineMessageId` from the send event and edit the message later.

### Participants

Ten new methods for managing group and channel members.

`get_participants(peer, limit=200)` fetches all members as a list of `ChatMember`.

`get_participants_filtered(peer, filter, limit)` fetches a filtered subset. Filter values: `"recent"`, `"admins"`, `"kicked"`, `"banned"`, `"bots"`.

`kick_participant(peer, user)` removes a user from the chat. They can rejoin if the chat is public or they have an invite link.

`ban_participant(peer, user)` permanently bans a user until an admin manually lifts it.

`ban_participant_until(peer, user, until_date)` bans until a unix timestamp, after which the ban lifts automatically.

`promote_participant(peer, user, rights)` promotes to admin with specific rights. Pass `rights=None` to grant all. Valid right strings: `"change_info"`, `"post_messages"`, `"edit_messages"`, `"delete_messages"`, `"ban_users"`, `"invite_users"`, `"pin_messages"`, `"add_admins"`, `"manage_call"`.

`demote_participant(peer, user)` strips all admin rights, leaving the user as a regular member.

`get_profile_photos(peer, limit=100)` returns a list of `(file_id, access_hash, dc_id)` tuples.

`search_peer(query)` searches the local peer cache by name or username and returns a list of peer identifier strings.

`signal_network_restored()` (sync, not async) tells the client network is back so it attempts reconnect immediately instead of waiting for the retry timer.

### Reactions and Polls

`delete_reaction(peer, msg_id, participant)` was in Rust but had no Python wrapper. Now exposed. Removes a specific user's reaction from a message, admin only.

`get_poll_results(peer, msg_id, poll_hash)` was in Rust but had no Python wrapper. Now exposed. Fetches and caches the latest poll results from Telegram.


## 0.2.2

Previous release.
