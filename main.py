import logging, os
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
REQUESTS_PER_MINUTE = int(os.getenv("REQUESTS_PER_MINUTE", "5"))

Path("data").mkdir(exist_ok=True)
SESSION_FILE = Path("data/telegram_session.txt")
LOG_FILE = Path("data/logs.txt")
if not SESSION_FILE.exists():
    raise SystemExit("No login session. Run `python login.py` first.")
client = TelegramClient(StringSession(SESSION_FILE.read_text().strip()), API_ID, API_HASH)
running = False
logging.basicConfig(level=logging.INFO)

def log(msg):
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"[{datetime.now(timezone.utc).isoformat()}] {msg}\\n")

def admin(update):
    return bool(update.effective_user and ADMIN_ID and update.effective_user.id == ADMIN_ID)

async def guard(update):
    if not admin(update):
        await update.effective_message.reply_text("غير مصرح لك.")
        return False
    return True

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await guard(update):
        await update.effective_message.reply_text("/status /me /run /stop /logs")

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await guard(update):
        await update.effective_message.reply_text(
            f"الحالة: {'🟢 يعمل' if running else '🔴 متوقف'}\\n"
            f"الحد المضبوط: {REQUESTS_PER_MINUTE} طلب/دقيقة")

async def me(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await guard(update): return
    user = await client.get_me()
    await update.effective_message.reply_text(
        f"الاسم: {user.first_name}\\nUsername: @{user.username or 'غير متوفر'}\\nID: {user.id}")

async def run_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global running
    if await guard(update):
        running = True
        log("Manager enabled")
        await update.effective_message.reply_text("🟢 تم التفعيل.")

async def stop_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global running
    if await guard(update):
        running = False
        log("Manager stopped")
        await update.effective_message.reply_text("🔴 تم الإيقاف.")

async def logs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await guard(update): return
    msg = LOG_FILE.read_text(encoding="utf-8")[-3500:] if LOG_FILE.exists() else "لا توجد سجلات."
    await update.effective_message.reply_text(msg or "السجل فارغ.")

async def post_init(app):
    await client.connect()
    if not await client.is_user_authorized():
        raise RuntimeError("Login expired. Run python login.py again.")
    log("Telegram account connected")

async def post_shutdown(app):
    if client.is_connected(): await client.disconnect()

def main():
    if not all([BOT_TOKEN, ADMIN_ID, API_ID, API_HASH]):
        raise SystemExit("Set BOT_TOKEN, ADMIN_ID, API_ID and API_HASH in hosting secrets.")
    app = (Application.builder().token(BOT_TOKEN).post_init(post_init)
           .post_shutdown(post_shutdown).build())
    for name, fn in [("start", start), ("status", status), ("me", me),
                     ("run", run_cmd), ("stop", stop_cmd), ("logs", logs)]:
        app.add_handler(CommandHandler(name, fn))
    app.run_polling()

if __name__ == "__main__":
    main()
