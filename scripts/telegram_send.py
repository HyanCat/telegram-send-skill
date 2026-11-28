#!/usr/bin/env python3
"""Send text, a UTF-8 Markdown document, or an original MP4 to Telegram."""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import curl_transport


def send_message(config, text, runner=None):
    if not isinstance(text, str) or not text or len(text.encode("utf-16-le")) // 2 > 3500:
        raise ValueError("MESSAGE_EMPTY_OR_TOO_LONG")
    target = curl_transport.load_target(config)
    body = json.dumps({"chat_id": target["chat_id"], "text": text,
                       "link_preview_options": {"is_disabled": True}},
                      ensure_ascii=False).encode("utf-8")
    with curl_transport.sealed(data=body) as descriptor:
        return curl_transport.send_sealed(target, "text", descriptor, runner=runner)


def send_document(config, document, caption="", runner=None, *, filename=None):
    document = Path(document)
    filename = document.name if filename is None else filename
    curl_transport.document_metadata(filename, caption)
    # Snapshot once; validation and upload use the same immutable bytes.
    with curl_transport.sealed(source=document) as descriptor:
        target = curl_transport.load_target(config)
        return curl_transport.send_sealed(target, "document", descriptor, runner=runner,
                                          filename=filename, caption=caption)


def send_mp4(config, document, expected_sha256, caption="", *, filename=None):
    document = Path(document)
    filename = document.name if filename is None else filename
    curl_transport.document_metadata(filename, caption, kind="mp4")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256):
        raise ValueError("Invalid expected SHA-256")
    with curl_transport.sealed(source=document, limit=curl_transport.MP4_LIMIT) as descriptor:
        size = os.fstat(descriptor).st_size
        if not size:
            raise ValueError("MP4 is empty")
        digest = hashlib.sha256()
        for offset in range(0, size, 65536):
            digest.update(os.pread(descriptor, 65536, offset))
        sha256 = digest.hexdigest()
        if sha256 != expected_sha256.lower():
            raise ValueError("MP4 SHA-256 does not match")
        config = Path(config)
        if config.parent.stat().st_uid != os.getuid():
            raise ValueError("Private config directory owner does not match")
        target = curl_transport.load_target(config)
        result = curl_transport.send_sealed(target, "mp4", descriptor, filename=filename, caption=caption)
        if result["state"] == "sent":
            return {**result, "file_name": filename, "file_size": size, "sha256": sha256}
        return result


def report_mp4(result):
    if result["state"] == "sent":
        fields = ("state", "message_id", "file_name", "file_size", "sha256")
        print(json.dumps({field: result[field] for field in fields}))
        return 0
    if result["state"] == "rejected":
        print(f'Telegram rejected the request (HTTP {result["http_status"]}). No retry was made.', file=sys.stderr)
        return 1
    if result["state"] == "not_sent":
        print("Not sent: curl could not start.", file=sys.stderr)
        return 2
    print("Delivery unknown. Check the chat before any manually authorized retry.", file=sys.stderr)
    return 3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path, help="private configuration file")
    parser.add_argument("message", nargs="?", help="text or document caption; omit to read stdin")
    parser.add_argument("--document", type=Path, help="UTF-8 Markdown (20 MiB) or original MP4 (50 MB)")
    parser.add_argument("--filename", help="optional outgoing basename matching the document type")
    parser.add_argument("--sha256", help="expected SHA-256 of the original MP4 (required for .mp4)")
    args = parser.parse_args()
    if args.filename is not None and args.document is None:
        parser.error("--filename requires --document")
    filename = args.filename if args.filename is not None else (args.document.name if args.document else "")
    if filename.lower().endswith(".mp4"):
        if args.sha256 is None or args.message is not None:
            parser.error("MP4 requires --sha256 and takes its optional caption from stdin")
        try:
            caption = ""
            if not sys.stdin.isatty():
                caption = sys.stdin.buffer.read(4 * curl_transport.CAPTION_LIMIT + 1).decode("utf-8")
            result = send_mp4(args.config.expanduser(), args.document.expanduser(), args.sha256,
                              caption, filename=filename)
        except (OSError, ValueError, RuntimeError):
            print("Not sent: check the private config, safe .mp4 basename, expected SHA-256, "
                  "UTF-8 caption (up to 1024 UTF-16 units), and nonempty regular file (up to 50,000,000 bytes).",
                  file=sys.stderr)
            return 2
        return report_mp4(result)
    if args.sha256 is not None:
        parser.error("--sha256 is only accepted for an MP4 document")
    try:
        message = args.message
        if message is None:
            message = "" if args.document and sys.stdin.isatty() else sys.stdin.read(32769)
        if args.document is not None:
            result = send_document(args.config.expanduser(), args.document.expanduser(), message,
                                   filename=args.filename)
        else:
            result = send_message(args.config.expanduser(), message)
    except (OSError, ValueError):
        print("Nothing sent: check the private configuration; text must be 1-3500 UTF-16 units. "
              "Documents must be nonempty regular UTF-8 files up to 20 MiB, with a safe "
              ".md/.markdown filename up to 128 UTF-8 bytes and a caption up to 1024 UTF-16 units.",
              file=sys.stderr)
        return 2
    if result["state"] == "rejected":
        print("Telegram rejected the request (HTTP {}). Nothing accepted; no retry was made."
              .format(result["http_status"]), file=sys.stderr)
        return 1
    if result["state"] == "not_sent":
        print("Request could not start. Nothing sent; check /usr/bin/curl.", file=sys.stderr)
        return 1
    if result["state"] != "sent":
        print("Delivery unconfirmed; the message or document may already be delivered. "
              "Check the chat before any manually authorized retry. No retry was made.", file=sys.stderr)
        return 1
    label = "Sent document" if args.document is not None else "Sent"
    print("{} (message id: {}).".format(label, result["message_id"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
