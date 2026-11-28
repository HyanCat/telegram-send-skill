# Telegram Send

Send text, UTF-8 Markdown documents, or original MP4 files to a Telegram bot chat using an on-demand CLI and an agent skill. Requires Linux, Python 3 and `/usr/bin/curl`.

Install as a Codex skill, then restart your agent session:

```sh
git clone https://github.com/HyanCat/telegram-send-skill.git ~/.codex/skills/telegram-send
cd ~/.codex/skills/telegram-send
```

The repository root is the skill directory; other agents that support `SKILL.md` can copy or clone it to their skills directory.

Create a private configuration from your own terminal:

```sh
python3 scripts/secure_config.py --config ~/.config/telegram-send/target.conf
```

Enter the bot token and numeric chat ID at the prompts. The bot must already be able to send to the chat. The script creates a private config and does not overwrite one. Keep the token and config out of version control and logs.

Send a message:

```sh
printf '%s' 'Hello from Telegram Send' | python3 scripts/telegram_send.py --config ~/.config/telegram-send/target.conf
```

Only a verified Telegram API success is reported as sent. If delivery is unconfirmed, check the chat before retrying. This CLI does not set up automatic event triggers.

Send a Markdown file with an optional summary (stdin supplies the caption):

```sh
python3 scripts/telegram_send.py --config /path/to/private/target.conf \
  --document /path/to/report.md < /path/to/summary.txt
```

Use `</dev/null` for no caption. For Markdown, the existing positional message can also supply the caption. `--filename report.md` overrides the outgoing basename without exposing local directories. Check the recipient's authorization and the file's content, name and source access before sending. Obtain Multica attachments using its authenticated CLI. Give the sender the existing private config path and keep credentials out of arguments, environment variables and logs.

| Input | CLI limit |
| --- | --- |
| Text | 1–3500 UTF-16 units (existing conservative limit) |
| Document caption | 0–1024 UTF-16 units, plain text |
| Markdown file | Nonempty regular UTF-8 file, no NUL, at most 20 MiB |
| MP4 file | Nonempty regular file, at most 50,000,000 bytes, with an expected SHA-256 |
| Outgoing basename | `.md`, `.markdown` or `.mp4`, up to 128 UTF-8 bytes with letters, numbers, spaces and `._()-`. Leading dots and surrounding whitespace are rejected. |

The CLI counts UTF-16 units conservatively (an emoji may count as two). Files are uploaded with multipart `sendDocument` as `text/markdown` or `video/mp4`, with type detection disabled. The CLI rejects symlinks at the document path, pipes and devices. Validation and upload use the same sealed in-memory snapshot. [Telegram Bot API](https://core.telegram.org/bots/api#senddocument)

Send a downloadable original MP4 using the expected hash from the approved source:

```sh
python3 scripts/telegram_send.py --config /path/to/private/target.conf \
  --document /path/to/final.mp4 --sha256 "$expected_sha256" < /dev/null
```

For a caption, give the command UTF-8 text on stdin. MP4 exit `0` returns a verified JSON receipt with the message ID, file name, byte count and SHA-256. Exit `1` means explicitly rejected, `2` means unsent, and `3` means delivery unknown. Record the MP4 receipt separately from any acceptance text already sent.

One invocation sends one message. For text and Markdown, exit `0` means Telegram accepted the message and returned a matching receipt. Exit `2` means local validation failed. Exit `1` reports a verified rejection, an unstartable curl, or an unknown result in stderr. Treat timeouts, disconnects, invalid responses, server errors and receipt mismatches as unknown. Keep any earlier confirmed receipts and verify the chat before a manually authorized retry. The CLI never automatically retries or changes bot rules.

Run isolated tests (Python standard library, Linux, curl and OpenSSL):

```sh
python3 -I -m unittest discover -s scripts -p 'test_*.py' -v
```

Tests create synthetic configs/files, mock fault paths, and use real curl against an ephemeral HTTPS server on `127.0.0.1`. They never load a user's config or contact Telegram. A real Telegram document delivery remains a separate, explicitly authorized validation step.
