# -*- coding: utf-8 -*-
"""إعدادات عامة آمنة للنشر — أسرارك في config_private.py (غير مرفوع)."""

# جلسة تيليجرام (قيم Telegram Desktop الرسمية العامة)
API_ID   = 2040
API_HASH = "b18441a1ff607e10a989891a5462e627"

# معاملات الشراء من تيليجرام مباشرة
CURRENCY           = "USD"   # عملة الحزمة (تشوف المتاح في options)
MAX_STARS_PER_ORDER = 100    # سقف تجريبي: لا نشتري حزمة أكبر من 100 نجمة
DAILY_SPEND_LIMIT  = 1       # أقصى عدد عمليات شراء باليوم (تجريبي)
AUTO_CONFIRM       = True    # True = ينفّذ الدفع آلياً إذا المسار يسمح؛
                             # False = يرسل لك رابط الدفع فقط للموافقة اليدوية

# سلوك
NOTIFY_SAVED = True
LOG_FILE     = "ledger.json"
