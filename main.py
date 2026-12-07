# -*- coding: utf-8 -*-
import asyncio
import logging
from telethon import TelegramClient
from telethon.sessions import StringSession

import config
from paybot import ToolState, buy_once, control_listener
from storage import Ledger

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


async def export_and_save_session(client: TelegramClient):
    """يحوّل الجلسة الحالية إلى StringSession ويرسلها إلى الرسائل المحفوظة."""
    exported = StringSession.save(client.session)
    if not exported:
        return
    msg = (
        "🔐 نسخة احتياطية من جلسة تيليجرام (StringSession)\n"
        "لا تشارك هذه السلسلة مع أي شخص لأنها تمنح صلاحية الدخول إلى حسابك.\n\n"
        f"`{exported}`"
    )
    await client.send_message("me", msg)


async def main():
    ledger = Ledger(config.LOG_FILE)
    state = ToolState()

    session_obj = StringSession(config.SESSION_STRING) if config.SESSION_STRING else config.SESSION
    client = TelegramClient(session_obj, config.API_ID, config.API_HASH)
    await client.start()

    # إذا لم تكن الجلسة قادمة مسبقاً من TELEGRAM_SESSION_STRING وتم تفعيل الحفظ، أرسلها للرسائل المحفوظة
    if config.SAVE_SESSION_TO_SAVED and not config.SESSION_STRING:
        await export_and_save_session(client)

    if config.RUN_MODE == "once":
        state.mode = "running"
        await buy_once(client, ledger, state)
        await client.disconnect()
        return

    await client.send_message(
        "me",
        "✅ بدأت جلسة أداة شراء النجوم من تيليجرام مباشرة (المسار الرسمي).\n"
        f"سقف الحزمة: {config.MAX_STARS_PER_ORDER} نجمة | حد يومي: {config.DAILY_SPEND_LIMIT}\n"
        f"التأكيد الآلي: {'مفعّل' if config.AUTO_CONFIRM else 'موقوف (رابط الدفع فقط)'}\n"
        "الأوامر: /start /pause /stop /status /buy /options /help",
    )

    await control_listener(client, ledger, state)
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
