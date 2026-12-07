import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# Optional local .env support for private development.
# No .env file is required; production values should come from hosting secrets.
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
SESSION_STRING = os.getenv("SESSION_STRING", "")
REQUESTS_PER_MINUTE = int(os.getenv("REQUESTS_PER_MINUTE", "5"))

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
LOG_FILE = DATA_DIR / "logs.txt"

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
running = False


def write_log(message: str) -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {message}\\n")


def is_admin(update: Update) -> bool:
    return bool(
        update.effective_user
        and ADMIN_ID
        and update.effective_user.id == ADMIN_ID
    )


async def require_admin(update: Update) -> bool:
    if not is_admin(update):
        if update.effective_message:
            await update.effective_message.reply_text("غير مصرح لك باستخدام هذا البوت.")
        return False
    return True


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await require_admin(update):
        return
    await update.effective_message.reply_text(
        "⭐ Telegram Account Manager\\n\\n"
        "/status - حالة النظام\\n"
        "/me - معلومات الحساب المرتبط\\n"
        "/run - تفعيل حالة النظام\\n"
        "/stop - إيقاف حالة النظام\\n"
        "/logs - عرض السجل"
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await require_admin(update):
        return
    state = "🟢 مفعّل" if running else "🔴 متوقف"
    await update.effective_message.reply_text(
        f"حالة النظام: {state}\\n"
        f"حد المعدل المضبوط: {REQUESTS_PER_MINUTE} طلب/دقيقة"
    )


async def me(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await require_admin(update):
        return
    try:
        account = await client.get_me()
        username = f"@{account.username}" if account.username else "غير متوفر"
        await update.effective_message.reply_text(
            "تم الاتصال بالحساب.\\n"
            f"الاسم: {account.first_name or 'غير متوفر'}\\n"
            f"Username: {username}\\n"
            f"ID: {account.id}"
        )
    except Exception:
        logger.exception("Could not read Telegram account")
        await update.effective_message.reply_text("تعذر قراءة معلومات الحساب. راجع سجلات الاستضافة.")


async def run_system(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global running
    if not await require_admin(update):
        return
    running = True
    write_log("System enabled by admin")
    await update.effective_message.reply_text("🟢 تم تفعيل حالة النظام.")


async def stop_system(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global running
    if not await require_admin(update):
        return
    running = False
    write_log("System stopped by admin")
    await update.effective_message.reply_text("🔴 تم إيقاف حالة النظام.")


async def logs(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await require_admin(update):
        return
    if not LOG_FILE.exists():
        await update.effective_message.reply_text("لا توجد سجلات بعد.")
        return
    content = LOG_FILE.read_text(encoding="utf-8")[-3500:]
    await update.effective_message.reply_text(content or "السجل فارغ.")


async def post_init(application: Application) -> None:
    await client.connect()
    if not await client.is_user_authorized():
        raise RuntimeError("SESSION_STRING is invalid or not authorized")
    write_log("Telegram user session connected")


async def post_shutdown(application: Application) -> None:
    if client.is_connected():
        await client.disconnect()


def validate_config() -> None:
    missing = []
    for name, value in {
        "BOT_TOKEN": BOT_TOKEN,
        "ADMIN_ID": ADMIN_ID,
        "API_ID": API_ID,
        "API_HASH": API_HASH,
        "SESSION_STRING": SESSION_STRING,
    }.items():
        if not value:
            missing.append(name)
    if missing:
        raise RuntimeError("Missing required hosting secrets: " + ", ".join(missing))


def main() -> None:
    validate_config()
    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("me", me))
    app.add_handler(CommandHandler("run", run_system))
    app.add_handler(CommandHandler("stop", stop_system))
    app.add_handler(CommandHandler("logs", logs))
    logger.info("Bot polling started")
    app.run_polling()


if __name__ == "__main__":
    main()
