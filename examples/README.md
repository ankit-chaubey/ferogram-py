# Examples

Each file is a short runnable script. Put your `api_id` and `api_hash` (from my.telegram.org) in the
`Client(...)` call at the top, and your bot token in the bot examples, before running them.

## Bots

| File | What it shows |
|---|---|
| `echo_bot.py` | Echo back incoming text messages. |
| `command_bot.py` | `/start` and `/help` commands plus an inline button callback. |
| `media_bot.py` | Chat actions, dice, and reacting to forwarded messages. |
| `transfer.py` | Download media with progress and a cancellable handle. |
| `search_bot.py` | Searching messages in a chat and globally. |
| `rich_message.py` | Rich messages from Markdown or HTML, and drafts. |
| `update_handlers.py` | One handler for each update type. |

## Groups and admin

| File | What it shows |
|---|---|
| `admin_tools.py` | Listing administrators, online count, unpinning all messages. |
| `group_management.py` | Forum topics, polls and message translation. |

## User accounts

| File | What it shows |
|---|---|
| `send_hi.py` | The smallest user-session script: send "hi" to Saved Messages. |
| `send_message.py` | Text with HTML and Markdown, and listing dialogs. |
| `send_media.py` | Sending a photo and a document. |
| `user_management.py` | Profile, contacts and full user info. |
| `userbot.py` | Handling private messages from a user account. |

## Raw API

| File | What it shows |
|---|---|
| `raw_invoke.py` | Calling any API method directly through `app.raw`. |
