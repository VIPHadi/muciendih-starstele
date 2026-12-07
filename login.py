import getpass, os
from pathlib import Path
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession

load_dotenv()
api_id = int(os.getenv("API_ID", "0"))
api_hash = os.getenv("API_HASH", "")
if not api_id or not api_hash:
    raise SystemExit("Set API_ID and API_HASH in hosting secrets.")

phone = input("Phone number in international format (e.g. +447...): ").strip()
if not phone.startswith("+"):
    raise SystemExit("Phone number must start with + and country code.")

client = TelegramClient(StringSession(), api_id, api_hash)
try:
    client.start(
        phone=phone,
        code_callback=lambda: input("Telegram login code: ").strip(),
        password=lambda: getpass.getpass("2FA password (if enabled): ")
    )
    session = client.session.save()
    Path("data").mkdir(exist_ok=True)
    path = Path("data/telegram_session.txt")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(session)
    print("Login successful. Session saved privately; it was not printed.")
finally:
    client.disconnect()
