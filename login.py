# -*- coding: utf-8 -*-
"""تشغيل لمرة واحدة → رقم + كود → ينشئ جلسة نصية ويرسلها للرسائل المحفوظة"""
from telethon.sync import TelegramClient
from telethon.sessions import StringSession
import config

# استخدام StringSession بدلاً من اسم ملف (الذي يُنشئ جلسة محلية)
with TelegramClient(StringSession(), config.API_ID, config.API_HASH) as client:
    me = client.get_me()
    session_string = client.session.save()

    # إرسال نص الجلسة إلى الرسائل المحفوظة (Saved Messages)
    client.send_message("me", f"Session String:\n\n{session_string}")

    print(f"تم إنشاء الجلسة: {me.first_name} (id={me.id})")
    print("تم إرسال نص الجلسة إلى الرسائل المحفوظة (Saved Messages).")
