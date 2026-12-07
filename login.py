# -*- coding: utf-8 -*-
"""سكريبت تسجيل الدخول وتوليد StringSession وحفظها في الرسائل المحفوظة."""
import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession

import config


async def main():
    client = TelegramClient(StringSession(), config.API_ID, config.API_HASH)
    await client.start()

    session_str = StringSession.save(client.session)
    msg = (
        "🔐 جلسة تيليجرام (StringSession)\n"
        "احتفظ بها بسرية ولا تشاركها مع أي شخص لأنها تمنح وصولاً إلى حسابك.\n\n"
        f"`{session_str}`"
    )
    await client.send_message("me", msg)
    print("تم إرسال StringSession إلى الرسائل المحفوظة بنجاح.")
    print(session_str)
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
