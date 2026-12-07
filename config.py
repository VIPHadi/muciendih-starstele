# -*- coding: utf-8 -*-
"""إعدادات عامة آمنة للنشر — الأسرار توضع في Secrets أو متغيرات البيئة."""
import os

SESSION_NAME = os.getenv("TELEGRAM_SESSION", "stars_topup_session")
SESSION_STRING = os.getenv("TELEGRAM_SESSION_STRING", "").strip()

# حفظ StringSession تلقائياً في الرسائل المحفوظة عند بدء الجلسة
SAVE_SESSION_TO_SAVED = os.getenv("SAVE_SESSION_TO_SAVED", "true").lower() == "true"

# قيم Telegram Desktop الرسمية العامة (يمكن تغييرها من Secrets)
API_ID = int(os.getenv("TELEGRAM_API_ID", "2040"))
API_HASH = os.getenv("TELEGRAM_API_HASH", "b18441a1ff607e10a989891a5462e627")

# إعدادات الشراء المباشر من تيليجرام
CURRENCY = os.getenv("STARS_CURRENCY", "USD").upper()
MAX_STARS_PER_ORDER = int(os.getenv("MAX_STARS_PER_ORDER", "100"))
DAILY_SPEND_LIMIT = int(os.getenv("DAILY_SPEND_LIMIT", "1"))
AUTO_CONFIRM = os.getenv("AUTO_CONFIRM", "false").lower() == "true"

# وضع التشغيل: "once" لدورة واحدة ثم خروج، أو "listen" للبقاء متصلاً واستقبال الأوامر
RUN_MODE = os.getenv("RUN_MODE", "once").lower()

# التنبيه والسجل
NOTIFY_SAVED = os.getenv("NOTIFY_SAVED", "true").lower() == "true"
LOG_FILE = os.getenv("LOG_FILE", "ledger.json")

try:
    from config_private import *  # noqa: F401,F403
except ImportError:
    pass
