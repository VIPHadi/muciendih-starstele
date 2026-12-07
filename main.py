# -*- coding: utf-8 -*-
"""نقطة التشغيل — تربط الجلسة + السجل + الحالة + المراقبة + التحكم."""
import asyncio, logging

from telethon import TelegramClient

import config
from storage import Ledger
from paybot import ToolState, watch, control_listener

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

async def main():
    ledger = Ledger(config.LOG_FILE)
    state = ToolState()
    client = TelegramClient(config.SESSION, config.API_ID, config.API_HASH)
    await client.start()
    me = await client.get_me()
    logging.info("الجلسة نشطة: %s (id=%s)", me.first_name, me.id)

    # إشعار بدء الجلسة محلياً في Saved Messages فقط — لا بيانات جلسة تُرسل لأي طرف
    await client.send_message(
        "me",
        "✅ بدأت جلسة أداة النجوم التجريبية.\n"
        f"سقف/عملية: {config.MAX_STARS_PER_PAYMENT} نجمة | حد يومي: {config.DAILY_SPEND_LIMIT}\n"
        f"الدفع التلقائي: {'مفعّل' if config.AUTO_PAY else 'موقوف (يدوي /pay)'}\n"
        "الأوامر: /start /pause /stop /status /help")

    await asyncio.gather(
        watch(client, ledger, state),
        control_listener(client, ledger, state),
    )

if __name__ == "__main__":
    asyncio.run(main())
