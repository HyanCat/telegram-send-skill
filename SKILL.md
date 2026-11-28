---
name: telegram-send
description: Send authorized text, UTF-8 Markdown, or SHA-256-verified original MP4 files to a configured Telegram chat. Use for Telegram delivery or bot setup.
---

# Send Telegram messages and files

Use the included scripts on Linux with Python 3 and `/usr/bin/curl`. Each invocation makes at most one HTTPS request, runs on demand and requires no background service or third-party Python packages. It does not subscribe to task events or change existing bot/background rules.

## Configure

Use an existing compatible private configuration if the user has one. Otherwise have the user run `scripts/secure_config.py --config /path/to/private/target.conf` in their own interactive terminal and enter their bot token and numeric chat ID there. The bot must be allowed to message the chosen chat. The config directory must be owned by the user and private, and the file is created with mode 0600 without overwriting an existing file. Do not request credentials in chat, command arguments, logs, or repository files. Do not call `getUpdates` on a bot used by another service.

## Send

When the user has authorized sending the content to the configured chat, run the bundled CLI with an absolute path to the existing private config. Only the sending program may read it; never inspect or print credentials. Check that the intended recipient can access the source material and that the content, links and filename are suitable for that recipient. Configuration alone is not proof of access rights. Download Multica attachments only via the authenticated Multica CLI, then inspect the downloaded content before sending; do not fetch Multica resource URLs directly.

Prefer a detailed text message. When it exceeds the CLI's 3500 UTF-16 unit text limit, prepare a complete UTF-8 Markdown file and a concise summary. If the task already has a suitable Markdown attachment, reuse it after the same access/content checks. Do not silently truncate the result or automatically split it into multiple messages.

Existing text invocation remains compatible:

```sh
printf '%s' 'Message text' | python3 /path/to/telegram-send/scripts/telegram_send.py --config /path/to/private/target.conf
```

For a summary and attachment, send them together in **one** document message. The summary is a plain text caption (up to 1024 UTF-16 units); Markdown inside the file is uploaded intact, without Telegram Markdown parsing:

```sh
python3 /path/to/telegram-send/scripts/telegram_send.py --config /path/to/private/target.conf \
  --document /path/to/report.md < /path/to/summary.txt
```

Markdown attachments must be nonempty regular UTF-8 files without NUL, at most 20 MiB, with an outgoing `.md` or `.markdown` extension.

Send an original MP4 as a standalone downloadable file. Use the expected SHA-256 from the approved source and keep any separate acceptance text in its own message.

```sh
python3 /path/to/telegram-send/scripts/telegram_send.py --config /path/to/private/target.conf \
  --document /path/to/final.mp4 --sha256 "$expected_sha256" < /dev/null
```

For an MP4 caption, pipe up to 1024 UTF-16 units of UTF-8 text into stdin. The CLI uploads a nonempty regular file up to 50,000,000 bytes using multipart `sendDocument` with MIME `video/mp4`. The same immutable file bytes are used for hash validation and upload. `--filename` can override the `.mp4` basename. For both attachment types, names may contain letters, numbers, spaces and `._()-`, with up to 128 UTF-8 bytes. Leading dots and surrounding whitespace are rejected.

Record each confirmed message separately. For MP4, exit `0` prints a JSON receipt with `message_id`, `file_name`, `file_size`, and `sha256` after validating the chat and document receipt. Exit `1` means Telegram rejected it, `2` means nothing was sent, and `3` means delivery is unknown. Text and Markdown use their existing text receipts and stderr status messages. The CLI omits the token, chat ID and raw API response from its output.

Never automatically retry, including on rate limits, timeouts, interrupted responses or an unknown result: the whole document and caption may already have arrived. Verify in the chat before any manually authorized retry; do not use `getUpdates`. There is no multi-request partial success within an invocation. If separate earlier calls already sent a summary or another part, preserve those confirmed results and do not resend the whole set. Report exactly which calls were confirmed and which remain unknown. This CLI does not provide a persistent duplicate-send journal; do not start concurrent or repeated invocations for the same delivery.

See the usage and test details. [English README](README.md) · [中文 README](README.zh-CN.md)
