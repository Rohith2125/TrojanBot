#!/usr/bin/env python3
"""Simple Telegram bot that sends a channel redirect link on /start."""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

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


def run_bot(token: str, channel_url: str) -> None:
    """Run the long-polling loop."""
    print(f"Bot is running. /start -> {channel_url}")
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

    if not token:
        print(
            "Error: BOT_TOKEN is not set.\n"
            "Copy .env.example to .env and set BOT_TOKEN from @BotFather.",
            file=sys.stderr,
        )
        sys.exit(1)

    run_bot(token, channel_url)


if __name__ == "__main__":
    main()
