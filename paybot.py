# -*- coding: utf-8 -*-
"""
شراء النجوم من تيليجرام مباشرة (بدون بوت تاجر) عبر المسار الرسمي:
  payments.getStarsTopupOptions -> payments.getPaymentForm(InputInvoiceStars,
  InputStorePaymentStarsTopup) -> payments.sendStarsForm / sendPaymentForm.
"""
import logging
import time
from telethon import events
from telethon.errors import RPCError
from telethon.tl.functions.payments import (
    GetPaymentFormRequest,
    GetStarsTopupOptionsRequest,
    SendPaymentFormRequest,
    SendStarsFormRequest,
)
from telethon.tl.types import (
    InputInvoiceStars,
    InputPaymentCredentialsSaved,
    InputStorePaymentStarsTopup,
)

import config
from storage import Ledger

log = logging.getLogger("paybot")


class ToolState:
    def __init__(self):
        self.mode = "stopped"
        self.stats = {"orders": 0, "completed": 0, "pending": 0, "errors": 0}


async def fetch_topup_options(client) -> list[dict]:
    """يقرأ حزم شحن النجوم الرسمية من تيليجرام — قراءة فقط."""
    raw_opts = await client(GetStarsTopupOptionsRequest())
    opts = getattr(raw_opts, "options", raw_opts)
    out = []
    for o in opts:
        out.append({
            "stars": int(o.stars),
            "currency": str(o.currency).upper(),
            "amount": int(o.amount),
            "product": getattr(o, "store_product", "") or "",
        })
    out.sort(key=lambda x: x["stars"])
    return out


def pick_option(options: list[dict]) -> dict | None:
    """يختار أصغر حزمة ضمن السقف والعملة المحددة."""
    for o in options:
        if o["stars"] <= config.MAX_STARS_PER_ORDER and o["currency"] == config.CURRENCY:
            return o
    return None


async def precheck(ledger: Ledger, state: ToolState, opt: dict) -> tuple[bool, str]:
    """فحص شروط الأمان قبل أي تنفيذ."""
    if state.mode != "running":
        return False, f"الأداة في وضع {state.mode}"
    if opt["stars"] > config.MAX_STARS_PER_ORDER:
        return False, f"الحزمة {opt['stars']} تتجاوز السقف {config.MAX_STARS_PER_ORDER}"
    if ledger.completed_today() >= config.DAILY_SPEND_LIMIT:
        return False, f"تم بلوغ الحد اليومي ({config.DAILY_SPEND_LIMIT} عملية مكتملة)"
    return True, "الشروط مستوفاة"


async def execute_order(client, opt: dict) -> tuple[str, str]:
    """
    ينفّذ الشراء عبر المسار الرسمي. يرجّع (الحالة، التفاصيل/الرابط).
    لا يتجاوز أي خطوة دفع خارجية؛ يعرض الرابط إذا تطلب المزوّد ذلك.
    """
    purpose = InputStorePaymentStarsTopup(
        stars=opt["stars"],
        currency=opt["currency"],
        amount=opt["amount"],
    )
    invoice = InputInvoiceStars(purpose=purpose)

    form = await client(GetPaymentFormRequest(invoice=invoice))
    form_id = form.form_id
    ftype = type(form).__name__

    if ftype == "PaymentFormStars":
        await client(SendStarsFormRequest(form_id=form_id, invoice=invoice))
        return "completed", f"تم دفع {opt['stars']} نجمة من رصيد النجوم"

    saved_credentials = getattr(form, "saved_credentials", None)
    url = getattr(form, "url", None) or ""

    if config.AUTO_CONFIRM and saved_credentials:
        cred_id = getattr(saved_credentials, "id", None)
        if cred_id:
            creds = InputPaymentCredentialsSaved(id=str(cred_id), tmp_password=b"")
            res = await client(
                SendPaymentFormRequest(
                    form_id=form_id,
                    invoice=invoice,
                    credentials=creds,
                    save=True,
                )
            )
            res_url = getattr(res, "confirmation_url", None) or getattr(res, "url", None)
            if res_url:
                return "pending_url", f"رابط تأكيد الدفع الرسمي: {res_url}"
            return "completed", f"تم إرسال طلب دفع {opt['stars']} نجمة بوسيلة الدفع المحفوظة"

    if not url:
        try:
            res = await client(
                SendPaymentFormRequest(
                    form_id=form_id,
                    invoice=invoice,
                    credentials=InputPaymentCredentialsSaved(id="", tmp_password=b""),
                    save=False,
                )
            )
            url = getattr(res, "confirmation_url", "") or getattr(res, "url", "") or ""
        except RPCError:
            url = ""

    return "pending_url", f"رابط الدفع الرسمي: {url or 'غير متوفر في الاستجابة الحالية'}"


async def notify(client, text: str):
    if config.NOTIFY_SAVED:
        try:
            await client.send_message("me", text)
        except Exception as e:
            log.warning("فشل إرسال التنبيه: %s", e)
    log.info(text)


def alert(kind: str, opt: dict | None = None, detail: str = "") -> str:
    t = time.strftime("%Y-%m-%d %H:%M:%S")
    s = f"🔔 [{kind}] {t}\n{detail}"
    if opt:
        s = (
            f"{s}\n— تفاصيل العملية —\n"
            f"المصدر: تيليجرام الرسمي\n"
            f"الكمية: {opt['stars']} نجمة\n"
            f"السعر: {opt['amount'] / 100:.2f} {opt['currency']}\n"
            f"الوقت: {t}"
        )
    return s


async def buy_once(client, ledger: Ledger, state: ToolState):
    """دورة شراء واحدة: قراءة -> فحص -> تنفيذ -> تنبيه -> تسجيل."""
    state.stats["orders"] += 1
    try:
        options = await fetch_topup_options(client)
        if not options:
            await notify(client, alert("خطأ", None, "لا توجد خيارات شحن متاحة حالياً"))
            return

        opt = pick_option(options)
        if opt is None:
            avail = "\n".join(
                f"• {o['stars']}⭐ = {o['amount'] / 100:.2f} {o['currency']}" for o in options
            )
            await notify(
                client,
                alert(
                    "رفض",
                    None,
                    f"لا توجد حزمة ضمن السقف ({config.MAX_STARS_PER_ORDER} نجمة) بعملة {config.CURRENCY}.\nالمتاح:\n{avail}",
                ),
            )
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
            await notify(
                client,
                alert(
                    "بانتظار الدفع ⏳",
                    opt,
                    f"{detail}\nافتح الرابط وأكمل الدفع يدوياً عبر مزوّد الدفع الرسمي.",
                ),
            )
    except RPCError as e:
        state.stats["errors"] += 1
        await notify(client, alert("خطأ RPC ❌", None, f"{type(e).__name__}: {e}"))
    except Exception as e:
        state.stats["errors"] += 1
        log.exception("buy_once")
        await notify(client, alert("خطأ غير متوقع ❌", None, str(e)))


async def control_listener(client, ledger: Ledger, state: ToolState):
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
        elif cmd == "/buy":
            await buy_once(client, ledger, state)
        elif cmd == "/options":
            opts = await fetch_topup_options(client)
            txt = "\n".join(
                f"• {o['stars']}⭐ = {o['amount'] / 100:.2f} {o['currency']}" for o in opts
            )
            await event.respond(f"حزم تيليجرام الرسمية:\n{txt or 'لا شيء'}")
        elif cmd == "/help":
            await event.respond("الأوامر: /start /pause /stop /status /buy /options /help")
