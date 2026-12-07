# Telegram Account Manager

A small Telegram bot + Telethon user-session manager. This repository intentionally contains **no credentials** and does not perform Stars purchases or payment-card testing.

## Configure hosting secrets

Add these environment variables in your hosting provider's **Secrets / Environment Variables** settings:

- `BOT_TOKEN` — token from BotFather
- `ADMIN_ID` — your numeric Telegram user ID
- `API_ID` — Telegram API ID
- `API_HASH` — Telegram API hash
- `SESSION_STRING` — your Telethon StringSession
- `REQUESTS_PER_MINUTE` — optional; defaults to `5`

Do not commit tokens, API hashes, session strings, or `.env` files to GitHub. Anyone with your session string may be able to access your Telegram account. If it is exposed, revoke active sessions from Telegram Settings > Devices.

## Run

```bash
pip install -r requirements.txt
python main.py
```

The bot supports `/start`, `/status`, `/me`, `/run`, `/stop`, and `/logs`.

`/run` and `/stop` only change the manager's in-memory enabled flag; they do not initiate purchases or background payment checks. The log is stored locally in `data/logs.txt`, so it may be ephemeral on some hosting platforms.

## GitHub

1. Create a new public repository.
2. Upload the project files, excluding `.env`, session files, and logs.
3. Configure the environment variables in your hosting provider's secret settings.
4. Deploy using the start command `python main.py`.

For production, use a persistent disk if you need logs to survive restarts.
