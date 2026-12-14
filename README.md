# Telegram Channel Redirect Bot

A minimal, zero-dependency Python Telegram bot. When a user clicks **Start** (`/start`), the bot replies with an inline button and link that opens `https://t.me/cashwalletofficialll`.

> **Note:** Telegram does not allow bots to silently auto-navigate a user's app when `/start` is clicked, so the bot responds immediately with a one-tap inline URL button.

## Run Locally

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
4. Start the bot:
   ```bash
   python3 bot.py
   ```

## Deploy on Render (Free Web Service)

1. In Render, click **+ New → Web Service** *(not Static Site)*.
2. Connect this GitHub repository.
3. Configure:
   - **Language:** `Python 3`
   - **Build Command:** `echo "No build needed"` (or leave blank)
   - **Start Command:** `python3 bot.py`
4. Add an Environment Variable:
   - `BOT_TOKEN` = your token from `@BotFather`
5. Click **Deploy Web Service**.

When `PORT` and `RENDER_EXTERNAL_URL` are present, `bot.py` automatically starts an HTTP server and registers a Telegram webhook.
