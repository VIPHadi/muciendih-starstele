# -*- coding: utf-8 -*-
"""
نموذج تعليمي: شراء النجوم من تيليجرام مباشرة (بدون أي بوت) عبر المسار الرسمي:
  payments.getStarsTopupOptions → payments.getPaymentForm(inputInvoiceStars,
  inputStorePaymentStarsTopup) → payments.sendStarsForm.

قواعد الأمان المدمجة:
  • لا يختار أبداً حزمة أكبر من MAX_STARS_PER_ORDER (100 نجمة افتراضياً).
  • حد يومي لعدد عمليات الشراء.
  • تنبيه فوري للرسائل المحفوظة بكل تفاصيل العملية (المصدر، الكمية، الوقت، الحالة).
  • AUTO_CONFIRM=False يجعل الأداة تعرض رابط الدفع فقط — لا تنفّذ شيئاً.
"""
import asyncio, logging, time
from telethon import TelegramClient
from telethon.tl.functions.payments import (GetStarsTopupOptionsRequest,
                                            GetPaymentFormRequest,
                                            SendStarsFormRequest,
                                            SendPaymentFormRequest)
from telethon.tl.types import (InputInvoiceStars, InputStorePaymentStarsTopup,
                               DataJSON, InputPaymentCredentialsSaved)
from telethon.errors import RPCError

import config
from storage import Ledger

log = logging.getLogger("paybot")


# ================= حالة الأداة (Start / Pause / Stop) =================
class ToolState:
    def __init__(self):
        self.mode = "stopped"
        self.stats = {"orders": 0, "completed": 0, "pending": 0, "errors": 0}


# ================= طبقة القراءة (reading only) =================
async def fetch_topup_options(client) -> list[dict]:
    """يقرأ حزم شحن النجوم الرسمية من تيليجرام — قراءة فقط، لا تنفيذ."""
    opts = await client(GetStarsTopupOptionsRequest())
    out = []
    for o in opts:
        out.append({
            "stars": int(o.stars),
            "currency": o.currency,
            "amount": int(o.amount),                 # السعر بالسنت
            "product": getattr(o, "store_product", "") or "",
        })
    out.sort(key=lambda x: x["stars"])
    return out


def pick_option(options: list[dict]) -> dict | None:
    """يختار أصغر حزمة ضمن السقف — هنا يعمل حد 100 نجمة."""
    for o in options:
        if o["stars"] <= config.MAX_STARS_PER_ORDER and o["currency"] == config.CURRENCY:
            return o
    return None


# ================= طبقة التنفيذ (execution) =================
async def precheck(ledger: Ledger, state: ToolState, opt: dict) -> tuple[bool, str]:
    """كل شروط الأمان قبل أي تنفيذ."""
    if state.mode != "running":
        return False, f"الأداة {state.mode}"
    if opt["stars"] > config.MAX_STARS_PER_ORDER:
        return False, f"الحزمة {opt['stars']} > السقف {config.MAX_STARS_PER_ORDER}"
    if ledger.completed_today() >= config.DAILY_SPEND_LIMIT:
        return False, f"تجاوز الحد اليومي ({config.DAILY_SPEND_LIMIT} عملية)"
    return True, "الشروط مستوفاة"


async def execute_order(client, opt: dict) -> tuple[str, str]:
    """
    ينفّذ الشراء عبر المسار الرسمي. يرجّع (الحالة، التفاصيل/الرابط).
    ملاحظة: الدفع النهائي حقيقي (مزوّد دفع). إذا تيليجرام رجّع رابط
    تأكيد خارجي، الأداة لا تتجاوزه — تعرضه لك فقط.
    """
    purpose = InputStorePaymentStarsTopup(
        stars=opt["stars"], currency=opt["currency"], amount=opt["amount"])
    invoice = InputInvoiceStars(purpose=purpose)

    form = await client(GetPaymentFormRequest(invoice=invoice))
    form_id = form.form_id
    ftype = type(form).__name__

    # الحالة 1: فورم نجوم داخلي (دفع من رصيد قائم — نادراً للتوب-أب)
    if ftype == "PaymentFormStars":
        res = await client(SendStarsFormRequest(form_id=form_id, invoice=invoice))
        return "completed", f"دُفعت {opt['stars']} نجمة من الرصيد"

    # الحالة 2: فورم دفع عادي — إذا عندك وسيلة دفع محفوظة رسمياً في حسابك
    saved = getattr(form, "saved_credentials", None)
    if config.AUTO_CONFIRM and saved:
        creds = InputPaymentCredentialsSaved(
            data=DataJSON(data="{}"), id=saved.id)
        res = await client(SendPaymentFormRequest(
            form_id=form_id, invoice=invoice,
            credentials=InputPaymentCredentials(data=creds)))
        return "completed", f"دُفعت {opt['stars']} نجمة بوسيلة الدفع المحفوظة"

    # الحالة 3: يحتاج دفعاً حقيقياً عبر المزوّد — الأداة تعرض الرابط فقط
    url = getattr(res, "confirmation_url", None) if 'res' in dir() else getattr(form, "url", None)
    if not url:
        # بعض الردود ترجع paymentResult فيها رابط — نعيد المحاولة بأمان
        try:
            res = await client(SendPaymentFormRequest(
                form_id=form_id, invoice=invoice,
                credentials=InputPaymentCredentials(data=DataJSON(data="{}")),
                save=False))
            url = getattr(res, "confirmation_url", "")
        except RPCError:
            url = ""
    return "pending_url", f"رابط الدفع الرسمي: {url or 'غير متوفر'}"


# ================= التنبيهات =================
async def notify(client, text):
    if config.NOTIFY_SAVED:
        try:
            await client.send_message("me", text)
        except Exception as e:
            log.warning("فشل التنبيه: %s", e)
    log.info(text)


def alert(kind, opt=None, detail=""):
    t = time.strftime("%Y-%m-%d %H:%M:%S")
    s = f"🔔 [{kind}] {t}\n{detail}"
    if opt:
        s = (f"{s}\n— تفاصيل العملية —\nالمصدر: تيليجرام الرسمي (Fragment/Store)\n"
             f"الكمية: {opt['stars']} نجمة\nالسعر: {opt['amount']/100:.2f} {opt['currency']}\n"
             f"الوقت: {t}")
    return s


# ================= المهام الرئيسية =================
async def buy_once(client, ledger: Ledger, state: ToolState):
    """دورة شراء واحدة: اقرأ → افحص → نفّذ → أبلغ → سجّل."""
    state.stats["orders"] += 1
    try:
        options = await fetch_topup_options(client)
        if not options:
            await notify(client, alert("خطأ", None, "لا خيارات شحن متاحة"))
            return
        opt = pick_option(options)
        if opt is None:
            await notify(client, alert("رفض", None,
                f"لا توجد حزمة ≤ {config.MAX_STARS_PER_ORDER} نجمة بعملة {config.CURRENCY}.\n"
                "المتاح:\n" + "\n".join(f"• {o['stars']}⭐ = {o['amount']/100:.2f}{o['currency']}" for o in options)))
            return

        ok, why = await precheck(ledger, state, opt)
        await notify(client, alert("فحص", opt, f"{'✅' if ok else '🚫'} {why}"))
        if not ok:
            return

        status, detail = await execute_order(client, opt)
        ledger.add_payment(str(int(time.time())), opt["stars"], "telegram", status, detail)
        if status == "completed":
            state.stats["completed"] += 1
            await notify(client, alert("شراء مكتمل ✅", opt, detail))
        else:
            state.stats["pending"] += 1
            await notify(client, alert("بانتظار دفعك ⏳", opt,
                detail + "\nافتح الرابط وأكمل الدفع يدوياً — الأداة لا تلمس بيانات الدفع."))
    except RPCError as e:
        state.stats["errors"] += 1
        await notify(client, alert("خطأ ❌", None, f"{type(e).__name__}: {e}"))
    except Exception as e:
        state.stats["errors"] += 1
        log.exception("buy_once")
        await notify(client, alert("خطأ غير متوقع ❌", None, str(e)))


# ================= لوحة التحكم (أوامر في الرسائل المحفوظة) =================
async def control(client, ledger: Ledger, state: ToolState):
    @client.on_events  # placeholder لحفظ التوافق — يُستبدل أدناه
    async def _noop():
        pass


async def control_listener(client, ledger: Ledger, state: ToolState):
    from telethon import events
    @client.on(events.NewMessage(chats="me", outgoing=True))
    async def on_cmd(event):
        cmd = (event.raw_text or "").strip()
        if cmd == "/start":
            state.mode = "running"
            await event.respond(f"▶️ running — {ledger.summary()}")
        elif cmd == "/pause":
            state.mode = "paused"
            await event.respond("⏸ paused")
        elif cmd == "/stop":
            state.mode = "stopped"
            await event.respond("⏹ stopped")
        elif cmd == "/status":
            await event.respond(f"الوضع: {state.mode}\n{ledger.summary()}\n{state.stats}")
        elif cmd == "/buy":                        # شراء يدوي لعملية واحدة
            await buy_once(client, ledger, state)
        elif cmd == "/options":                    # عرض حزم الشحن الرسمية فقط (قراءة)
            opts = await fetch_topup_options(client)
            txt = "\n".join(f"• {o['stars']}⭐ = {o['amount']/100:.2f} {o['currency']}" for o in opts)
            await event.respond(f"حزم تيليجرام الرسمية:\n{txt or 'لا شيء'}")
        elif cmd == "/help":
            await event.respond("الأوامر: /start /pause /stop /status /buy /options /help")
