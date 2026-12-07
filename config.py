# -*- coding: utf-8 -*-
"""إعدادات عامة آمنة للنشر — الأسرار تُخزّن في Secrets أو config_private.py."""
import os

SESSION = os.getenv("TELEGRAM_SESSION", "stars_topup_session")
SESSION_STRING = os.getenv("TELEGRAM_SESSION_STRING", "").strip()

# حفظ سترينغ الجلسة تلقائياً في الرسائل المحفوظة عند بدء الجلسة
SAVE_SESSION_TO_SAVED = os.getenv("SAVE_SESSION_TO_SAVED", "true").lower() == "true"

API_ID = int(os.getenv("TELEGRAM_API_ID", "2040"))
API_HASH = os.getenv("TELEGRAM_API_HASH", "b18441a1ff607e10a989891a5462e627")

# معاملات الشراء من تيليجرام مباشرة
CURRENCY = os.getenv("STARS_CURRENCY", "USD")
MAX_STARS_PER_ORDER = int(os.getenv("MAX_STARS_PER_ORDER", "100"))
DAILY_SPEND_LIMIT = int(os.getenv("DAILY_SPEND_LIMIT", "1"))
AUTO_CONFIRM = os.getenv("AUTO_CONFIRM", "false").lower() == "true"

# وضع التشغيل: "once" لتنفيذ دورة واحدة ثم الخروج، أو "listen" للبقاء متصلاً
RUN_MODE = os.getenv("RUN_MODE", "once")

NOTIFY_SAVED = os.getenv("NOTIFY_SAVED", "true").lower() == "true"
LOG_FILE = os.getenv("LOG_FILE", "ledger.json")

try:
    from config_private import *  # noqa: F401,F403
except ImportError:
    pass
