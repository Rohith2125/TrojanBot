#!/usr/bin/env python3
"""Simple Telegram bot that sends a channel redirect link on /start.

Supports:
- Local / Background Worker mode (long polling via getUpdates)
- Web Service mode (e.g. Render free tier): binds to $PORT and automatically
  uses Telegram webhooks when RENDER_EXTERNAL_URL or WEBHOOK_URL is set.
"""

import hashlib
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional

DEFAULT_CHANNEL_URL = "https://t.me/cashwalletofficialll"
POLL_TIMEOUT = 30


def load_dotenv(path: Path) -> None:
    """Load key=value pairs from a .env file into os.environ if not already set."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def telegram_api(token: str, method: str, payload: dict, timeout: int = 15) -> dict:
    """Call a Telegram Bot API method and return the decoded JSON response."""
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def is_start_command(text: str) -> bool:
    """Return True if text is a /start command (with optional @botname or payload)."""
    first_token = text.strip().split(maxsplit=1)[0] if text.strip() else ""
    return first_token == "/start" or first_token.startswith("/start@")


def send_channel_redirect(token: str, chat_id: int, channel_url: str) -> dict:
    """Reply with a channel link and inline redirect button."""
    payload = {
        "chat_id": chat_id,
        "text": f"Welcome! Tap the button below to open our channel:\n{channel_url}",
        "reply_markup": {
            "inline_keyboard": [
                [{"text": "🚀 Open Channel", "url": channel_url}]
            ]
        },
    }
    return telegram_api(token, "sendMessage", payload)


def handle_update(token: str, update: dict, channel_url: str) -> None:
    """Process a single Telegram update."""
    message = update.get("message")
    if not isinstance(message, dict):
        return
    text = message.get("text")
    chat = message.get("chat")
    if not isinstance(text, str) or not isinstance(chat, dict):
        return
    chat_id = chat.get("id")
    if chat_id is None:
        return

    if is_start_command(text):
        send_channel_redirect(token, chat_id, channel_url)


def make_http_handler(token: str, channel_url: str, webhook_secret: Optional[str] = None):
    """Build an HTTP handler for health checks and optional Telegram webhooks."""

    class BotHTTPHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"OK")

        def do_HEAD(self) -> None:
            self.send_response(200)
            self.end_headers()

        def do_POST(self) -> None:
            if not webhook_secret or self.path != "/webhook":
                self.send_response(404)
                self.end_headers()
                return

            incoming_secret = self.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
            if incoming_secret != webhook_secret:
                self.send_response(403)
                self.end_headers()
                return

            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                update = json.loads(raw.decode("utf-8"))
                handle_update(token, update, channel_url)
            except Exception as err:
                print(f"Webhook handler error: {err}", file=sys.stderr)

            self.send_response(200)
            self.end_headers()

        def log_message(self, format: str, *args) -> None:
            # Suppress noisy per-request HTTP logs.
            pass

    return BotHTTPHandler


def run_webhook(token: str, channel_url: str, port: int, base_url: str) -> None:
    """Run in webhook mode for Web Service hosts like Render."""
    secret = hashlib.sha256(token.encode("utf-8")).hexdigest()[:32]
    webhook_url = f"{base_url.rstrip('/')}/webhook"

    server = ThreadingHTTPServer(("0.0.0.0", port), make_http_handler(token, channel_url, secret))

    def register_webhook() -> None:
        try:
            res = telegram_api(
                token,
                "setWebhook",
                {
                    "url": webhook_url,
                    "secret_token": secret,
                    "allowed_updates": ["message"],
                },
            )
            print(f"Webhook registered: {webhook_url} -> {res.get('ok')}")
        except Exception as err:
            print(f"Failed to register webhook: {err}", file=sys.stderr)

    threading.Thread(target=register_webhook, daemon=True).start()
    print(f"Bot webhook server listening on 0.0.0.0:{port}. /start -> {channel_url}")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBot stopped.")
    finally:
        server.server_close()


def run_polling(token: str, channel_url: str, port: Optional[int] = None) -> None:
    """Run the long-polling loop (with optional health-check server if PORT is set)."""
    if port is not None:
        server = ThreadingHTTPServer(("0.0.0.0", port), make_http_handler(token, channel_url))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        print(f"Health-check server listening on 0.0.0.0:{port}")

    try:
        telegram_api(token, "deleteWebhook", {"drop_pending_updates": False})
    except Exception as err:
        print(f"Note: deleteWebhook skipped ({err})", file=sys.stderr)

    print(f"Bot is polling. /start -> {channel_url}")
    offset = 0

    while True:
        try:
            response = telegram_api(
                token,
                "getUpdates",
                {
                    "offset": offset,
                    "timeout": POLL_TIMEOUT,
                    "allowed_updates": ["message"],
                },
                timeout=POLL_TIMEOUT + 10,
            )
            if not response.get("ok"):
                print(f"Telegram API error: {response}", file=sys.stderr)
                time.sleep(3)
                continue

            for update in response.get("result", []):
                offset = max(offset, update["update_id"] + 1)
                handle_update(token, update, channel_url)

        except KeyboardInterrupt:
            print("\nBot stopped.")
            break
        except urllib.error.HTTPError as err:
            body = err.read().decode("utf-8", errors="replace")
            print(f"HTTP {err.code}: {body}", file=sys.stderr)
            if err.code == 401:
                print("Invalid BOT_TOKEN. Exiting.", file=sys.stderr)
                sys.exit(1)
            time.sleep(3)
        except Exception as err:
            print(f"Polling error: {err}", file=sys.stderr)
            time.sleep(3)


def main() -> None:
    load_dotenv(Path(__file__).resolve().parent / ".env")

    token = os.environ.get("BOT_TOKEN", "").strip()
    channel_url = os.environ.get("CHANNEL_URL", DEFAULT_CHANNEL_URL).strip()
    port_raw = os.environ.get("PORT", "").strip()
    port = int(port_raw) if port_raw else None
    webhook_base = (
        os.environ.get("WEBHOOK_URL", "").strip()
        or os.environ.get("RENDER_EXTERNAL_URL", "").strip()
    )

    if not token:
        print(
            "Error: BOT_TOKEN is not set.\n"
            "Copy .env.example to .env and set BOT_TOKEN from @BotFather.",
            file=sys.stderr,
        )
        sys.exit(1)

    if port is not None and webhook_base:
        run_webhook(token, channel_url, port, webhook_base)
    else:
        run_polling(token, channel_url, port)


if __name__ == "__main__":
    main()
