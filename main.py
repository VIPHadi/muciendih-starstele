# -*- coding: utf-8 -*-
import asyncio, logging
from telethon import TelegramClient
import config
from storage import Ledger
from paybot import ToolState, control_listener

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

async def main():
    ledger = Ledger(config.LOG_FILE)
    state = ToolState()
    client = TelegramClient(config.SESSION, config.API_ID, config.API_HASH)
    await client.start()

    await client.send_message(
        "me",
        "✅ بدأت جلسة أداة شراء النجوم من تيليجرام مباشرة (المسار الرسمي).\n"
        f"سقف الحزمة: {config.MAX_STARS_PER_ORDER} نجمة | حد يومي: {config.DAILY_SPEND_LIMIT}\n"
        f"التأكيد الآلي: {'مفعّل' if config.AUTO_CONFIRM else 'موقوف (رابط الدفع فقط)'}\n"
        "الأوامر: /start /pause /stop /status /buy /options /help")

    await control_listener(client, ledger, state)
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
