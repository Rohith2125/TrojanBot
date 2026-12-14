# Telegram Channel Redirect Bot

A minimal, zero-dependency Python Telegram bot. When a user clicks **Start** (`/start`), the bot replies with an inline button and link that opens `https://t.me/cashwalletofficialll`.

> **Note:** Telegram does not allow bots to silently auto-navigate a user's app when `/start` is clicked, so the bot responds immediately with a one-tap inline URL button.

## Setup

1. Open [@BotFather](https://t.me/BotFather) on Telegram, run `/newbot`, and copy your bot token.
2. Create a `.env` file from the example:
   ```bash
   cp .env.example .env
   ```
3. Paste your token into `.env`:
   ```env
   BOT_TOKEN=123456789:ABCdef...
   CHANNEL_URL=https://t.me/cashwalletofficialll
   ```

## Run

```bash
python3 bot.py
```

Press `Ctrl+C` to stop the bot.
