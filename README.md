# Telegram Account Manager — phone login

## Hosting secrets
Set `API_ID`, `API_HASH`, `BOT_TOKEN`, `ADMIN_ID`. `REQUESTS_PER_MINUTE` is optional (default 5).

## First login (interactive Codespace terminal or trusted computer)
```bash
pip install -r requirements.txt
python login.py
```
Enter your phone number with country code, Telegram login code, and 2FA password if requested. The session is saved to `data/telegram_session.txt`; it is never printed or sent to Saved Messages.

## Run the bot
```bash
python main.py
```
Commands: `/start`, `/status`, `/me`, `/run`, `/stop`, `/logs`.

`/run` and `/stop` only toggle manager state. No card generation, payment testing, payment bypass, or automatic Stars purchases are included.

GitHub Actions runners are normally temporary and are not suitable for interactive phone login. Run login in a trusted interactive Codespace or local computer, then keep the ignored session file on a private persistent host. Never commit the session file to a public repository. A session grants account access; revoke it in Telegram Settings > Devices if exposed.
