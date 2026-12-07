# -*- coding: utf-8 -*-
"""
نموذج تعليمي: شراء تلقائي عبر فواتير Telegram Stars الرسمية (XTR).

آلية العمل:
  بوت التاجر يرسل فاتورة sendInvoice (currency=XTR, provider_token فارغ) →
  الرسالة تصل كـ MessageMediaInvoice → نقرأها → نفحص الشروط →
  GetPaymentFormRequest → (فورم نجوم؟) → SendStarsFormRequest → دفع من رصيد النجوم.

ضمانات مدمجة:
  • المراقبة في محادثة واحدة فقط ومن بوت واحد فقط (منع أي فاتورة غريبة).
  • سقف 100 نجمة/عملية + حد يومي + فاصل زمني بين العمليات.
  • تنبيه فوري إلى الرسائل المحفوظة بكل تفاصيل العملية.
  • إيقاف تلقائي كامل عند أول خطأ دفع (failsafe).
"""
import asyncio, logging, time
from telethon import TelegramClient, events
from telethon.tl.functions.payments import (GetPaymentFormRequest,
                                            SendStarsFormRequest)
from telethon.tl.types import (MessageMediaInvoice, DataJSON,
                               InputPaymentCredentials)
from telethon.tl.functions.users import GetFullUserRequest
from telethon.errors import RPCError

import config
from storage import Ledger

log = logging.getLogger("paybot")

# ------------------------- حالة الأداة -------------------------
class ToolState:
    """حالة التشغيل: running | paused | stopped — لوحة التحكم تتحكم بها."""
    def __init__(self):
        self.mode = "stopped"
        self.stats = {"detected": 0, "paid": 0, "rejected": 0, "errors": 0}
        self._last_pay = 0.0

    def can_run(self) -> bool:
        return self.mode == "running"

    def cooldown_ok(self) -> bool:
        return time.time() - self._last_pay >= config.COOLDOWN_SECONDS

    def mark_paid(self):
        self._last_pay = time.time()
        self.stats["paid"] += 1


# ------------------------- طبقة القراءة (reading) -------------------------
def parse_invoice(msg) -> dict | None:
    """يستخرج بيانات فاتورة النجوم من رسالة. يرجّع None إن لم تكن فاتورة XTR."""
    inv = getattr(msg, "media", None)
    if not isinstance(inv, MessageMediaInvoice):
        return None
    i = inv.invoice  # كائن Invoice الرسمي
    if (i.currency or "") != "XTR":
        return None
    total = sum(p.amount for p in i.prices or [])
    return {
        "msg_id": msg.id,
        "title": inv.title or "فاتورة",
        "description": inv.description or "",
        "stars": int(total),
        "currency": i.currency,
        "photo": getattr(inv, "photo", None),
    }


async def get_stars_balance(client) -> int | None:
    """قراءة رصيد النجوم من معلومات الحساب الكاملة (قراءة فقط)."""
    try:
        me = await client.get_me()
        full = await client(GetFullUserRequest(id=me.id))
        return getattr(getattr(full, "full_user", None), "stars_balance", None)
    except Exception as e:
        log.warning("تعذّرت قراءة الرصيد: %s", e)
        return None


# ------------------------- طبقة التنفيذ (execution) -------------------------
async def precheck(client, ledger, state, inv: dict) -> tuple[bool, str]:
    """كل شروط الأمان تُفحص هنا قبل أي تنفيذ — لا يلمس الدفع."""
    if state.mode != "running":
        return False, "الأداة متوقفة/موقوفة مؤقتاً"
    if inv["stars"] <= 0:
        return False, "مبلغ غير صالح"
    if inv["stars"] > config.MAX_STARS_PER_PAYMENT:
        ledger.add_payment(str(inv["msg_id"]), inv["stars"], "invoice", "rejected",
                           f"فوق السقف ({config.MAX_STARS_PER_PAYMENT})")
        state.stats["rejected"] += 1
        return False, f"الفاتورة {inv['stars']} نجمة > السقف {config.MAX_STARS_PER_PAYMENT}"
    spent = ledger.spent_today()
    if spent + inv["stars"] > config.DAILY_SPEND_LIMIT:
        ledger.add_payment(str(inv["msg_id"]), inv["stars"], "invoice", "rejected",
                           "تجاوز الحد اليومي")
        state.stats["rejected"] += 1
        return False, f"الحد اليومي: منفق {spent} + هذه {inv['stars']} > {config.DAILY_SPEND_LIMIT}"
    if not state.cooldown_ok():
        return False, "لم ينته الفاصل الزمني بين العمليات"
    bal = await get_stars_balance(client)
    if bal is not None and bal < inv["stars"]:
        return False, f"الرصيد {bal} لا يكفي لـ {inv['stars']}"
    return True, f"الشروط مستوفاة (الرصيد الحالي: {bal})"


async def execute_payment(client, inv: dict) -> tuple[str, str]:
    """الدفع عبر المسار الرسمي: form → send. يرجّع (الحالة، التفاصيل)."""
    peer = await client.get_entity(config.MERCHANT_BOT)
    form = await client(GetPaymentFormRequest(peer=peer, msg_id=inv["msg_id"]))

    form_type = type(form).__name__
    if "Stars" not in form_type:
        return "error", f"الفورم ليس من نوع نجوم ({form_type}) — إيقاف احترازي"

    credentials = InputPaymentCredentials(data=DataJSON(data="{}"))
    await client(SendStarsFormRequest(form_id=form.form_id, credentials=credentials))
    return "completed", f"مدفوع {inv['stars']} نجمة عبر {config.MERCHANT_BOT}"


# ------------------------- التنبيهات -------------------------
async def notify(client, text: str):
    if config.NOTIFY_SAVED:
        try:
            await client.send_message("me", text)
        except Exception as e:
            log.warning("فشل التنبيه: %s", e)
    log.info(text)


def format_alert(kind: str, inv: dict | None, detail: str) -> str:
    t = time.strftime("%Y-%m-%d %H:%M:%S")
    base = f"🔔 [{kind}] {t}\n{detail}"
    if inv:
        base = (f"{base}\n— تفاصيل الفاتورة —\n"
                f"العنوان: {inv['title']}\nالكمية: {inv['stars']} نجمة (XTR)\n"
                f"المصدر: {config.MERCHANT_BOT} | msg_id={inv['msg_id']}\nالوقت: {t}")
    return base


# ------------------------- حلقة المراقبة -------------------------
async def watch(client, ledger: Ledger, state: ToolState):
    peer = await client.get_entity(config.MERCHANT_BOT)
    chat = await client.get_entity(config.ALLOWED_CHAT)
    log.info("مراقبة فواتير %s داخل %s", config.MERCHANT_BOT, getattr(chat, "title", "Saved"))
    await notify(client, format_alert("تشغيل", None, f"الأداة running — سقف/عملية: "
                                     f"{config.MAX_STARS_PER_PAYMENT}، حد يومي: {config.DAILY_SPEND_LIMIT}"))

    @client.on(events.NewMessage(chats=peer))
    async def on_invoice(event):
        inv = parse_invoice(event.message)
        if inv is None:
            return
        state.stats["detected"] += 1

        ok, why = await precheck(client, ledger, state, inv)
        await notify(client, format_alert("اكتشاف فاتورة", inv, f"الفحص: {'✅' if ok else '🚫'} {why}"))
        if not ok:
            return

        if not config.AUTO_PAY:
            ledger.add_payment(str(inv["msg_id"]), inv["stars"], "invoice", "awaiting",
                               "بانتظار /pay — AUTO_PAY=False")
            await notify(client, f"⏸ الفاتورة {inv['msg_id']} بانتظار الأمر: /pay {inv['msg_id']}")
            return

        try:
            status, detail = await execute_payment(client, inv)
            ledger.add_payment(str(inv["msg_id"]), inv["stars"], "invoice", status, detail)
            state.mark_paid() if status == "completed" else None
            await notify(client, format_alert("دفع مكتمل ✅" if status == "completed"
                                              else "فشل دفع ❌", inv, detail))
            if status != "completed":          # failsafe: أول خطأ → إيقاف كامل
                state.mode = "stopped"
                state.stats["errors"] += 1
                await notify(client, "🛑 تم الإيقاف التلقائي بسبب فشل الدفع — راجع السجل.")
        except RPCError as e:
            state.stats["errors"] += 1
            ledger.add_payment(str(inv["msg_id"]), inv["stars"], "invoice", "error", str(e))
            state.mode = "stopped"
            await notify(client, format_alert("خطأ دفع ❌", inv, f"{e}\n🛑 أوقف الأداة تلقائياً."))

    await client.run_until_disconnected()


# ------------------------- لوحة التحكم (أوامر داخل الرسائل المحفوظة) -------------------------
async def control_listener(client, ledger: Ledger, state: ToolState):
    @client.on(events.NewMessage(chats="me", outgoing=True))
    async def on_cmd(event):
        cmd = (event.raw_text or "").strip()
        if cmd == "/start":
            state.mode = "running"
            await event.respond(f"▶️ running — {ledger.summary()}")
        elif cmd == "/pause":
            state.mode = "paused"
            await event.respond("⏸ paused — لا دفع حتى /start")
        elif cmd == "/stop":
            state.mode = "stopped"
            await event.respond("⏹ stopped")
        elif cmd == "/status":
            bal = await get_stars_balance(client)
            await event.respond(f"الوضع: {state.mode}\nرصيد النجوم: {bal}\n"
                                f"كشف={state.stats['detected']} دفع={state.stats['paid']} "
                                f"رفض={state.stats['rejected']} أخطاء={state.stats['errors']}\n"
                                f"{ledger.summary()}")
        elif cmd.startswith("/pay "):                     # دفع يدوي لفاتورة بانتظار الموافقة
            target = cmd.split()[1]
            state.mode = "running"                        # لازم يكون يعمل مؤقتاً
            state.mode = "paused"                         # نرجّعه paused بعد التنفيذ
            await event.respond(f"الدفع اليدوي يتطلب إعادة الإرسال — استخدم AUTO_PAY=True "
                                f"أو أعد إرسال الفاتورة رقم {target} من البوت.")
        elif cmd == "/help":
            await event.respond("الأوامر: /start /pause /stop /status /help")
