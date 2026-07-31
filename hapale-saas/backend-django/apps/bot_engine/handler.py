"""Bot message handler — in-place edit, RAG support, Persian language."""
import logging
import re
import requests
from django.conf import settings
from apps.bot_engine.utils import (
    send_platform_message,
    edit_platform_message,
    answer_platform_callback,
    build_inline_keyboard,
    build_contact_keyboard,
    build_remove_keyboard,
    send_bale_invoice,
    send_telegram_invoice,
    answer_pre_checkout,
    download_bot_file,
)

logger = logging.getLogger(__name__)

WEBSITE_URL = "https://hapale.ir"
SHOP_URL = "https://hapale.ir/shop"

BACK_BTN = [{"text": "\U0001f519 بازگشت به منو", "callback_data": "menu_back"}]


# ─── Rule-based keyword responses (Persian) ───
_RULES = [
    {
        "keywords": ["سلام", "درود", "خسته نباشید", "hello", "hi"],
        "reply": "سلام! 👋\nبه فروشگاه ما خوش آمدید.\nچطور می‌تونم کمکتون کنم؟",
    },
    {
        "keywords": ["قیمت", "هزینه", "چنده", "price", "cost"],
        "reply": "برای دیدن قیمت‌ها لطفاً از بخش **فروشگاه** در منوی اصلی دیدن کنید.",
    },
    {
        "keywords": ["سفارش", "پیگیری", "ارسال", "وضعیت", "order", "track"],
        "reply": "برای پیگیری سفارش، شماره تلفن یا شماره سفارش خود را ارسال کنید.\n\nمثال: ۰۹۱۲۱۲۳۴۵۶۷ یا #۱۲۳۴",
    },
    {
        "keywords": ["برگشت", "مرجوع", "return", "refund"],
        "reply": "برای مرجوعی و بازپرداخت با تیم پشتیبانی ما تماس بگیرید.\nهمچنین می‌توانید قوانین مرجوعی را در وب‌سایت مشاهده کنید.",
    },
    {
        "keywords": ["پرداخت", "کارت", "کیف پول", "payment", "pay"],
        "reply": "شما می‌توانید از طریق:\n• **کیف پول بله**\n• **کارت به کارت**\n\nپرداخت کنید.\nاز بخش **پرداخت فاکتور** در منوی اصلی استفاده کنید.",
    },
    {
        "keywords": ["کمک", "پشتیبانی", "help", "support"],
        "reply": "من اینجا هستم که کمکتون کنم!\n\nمی‌تونید درباره این موضوعات بپرسید:\n• محصولات و قیمت‌ها\n• پیگیری سفارش\n• روش‌های پرداخت\n• قوانین فروشگاه",
    },
    {
        "keywords": ["محصول", "کاتالوگ", "product", "catalog"],
        "reply": "برای مشاهده محصولات لطفاً از بخش **فروشگاه** در منوی اصلی استفاده کنید.",
    },
]


# ─── Keyboard builders ───

def get_main_menu_keyboard() -> dict:
    return build_inline_keyboard([
        [{"text": "\U0001f6d2 فروشگاه", "callback_data": "menu_shop"}],
        [{"text": "\U0001f4e6 سفارش‌های من", "callback_data": "menu_orders"}],
        [{"text": "\U0001f4ac پشتیبانی (چت AI)", "callback_data": "menu_support"}],
        [{"text": "\U0001f310 اطلاعات وب‌سایت", "callback_data": "menu_website"}],
    ])


def get_shop_keyboard() -> dict:
    return build_inline_keyboard([
        [{"text": "\U0001f517 مشاهده فروشگاه", "url": SHOP_URL}],
        BACK_BTN,
    ])


def get_orders_keyboard() -> dict:
    return build_inline_keyboard([
        [{"text": "\U0001f310 پیگیری در وب‌سایت", "url": f"{WEBSITE_URL}/orders"}],
        BACK_BTN,
    ])


def get_orders_result_keyboard(order_id=None) -> dict:
    rows = []
    if order_id:
        rows.append([{"text": f"\U0001f4b3 پرداخت سفارش #{order_id}", "callback_data": f"pay_order_{order_id}"}])
    rows.append([{"text": "\U0001f4e6 پیگیری سفارش دیگر", "callback_data": "menu_orders"}])
    rows.append(BACK_BTN)
    return build_inline_keyboard(rows)


def get_support_keyboard() -> dict:
    return build_inline_keyboard([BACK_BTN])


def get_website_keyboard() -> dict:
    return build_inline_keyboard([
        [{"text": "\U0001f517 مشاهده وب‌سایت", "url": WEBSITE_URL}],
        [{"text": "\U0001f6d2 رفتن به فروشگاه", "url": SHOP_URL}],
        BACK_BTN,
    ])


# ─── Message text builders (Persian) ───

def get_welcome_message(first_name: str = "") -> str:
    name = f" {first_name}" if first_name else ""
    return (
        f"سلام{name}! 👋\n\n"
        "من دستیار هوشمند فروشگاه هستم.\n"
        "چطور می‌تونم کمکتون کنم؟\n\n"
        "لطفاً یکی از گزینه‌های زیر را انتخاب کنید:"
    )


def get_shop_message() -> str:
    return (
        "🛍️ فروشگاه\n\n"
        " آخرین محصولات و پیشنهادات ما را ببینید!\n"
        "برای مشاهده کاتالوگ کامل به فروشگاه مراجعه کنید."
    )


def get_orders_message() -> str:
    return (
        "📦 سفارش‌های من\n\n"
        "شماره تلفن یا شماره سفارش خود را ارسال کنید\n"
        "تا سفارش‌هایتان را نشان بدهم.\n\n"
        "💡 از دکمه «اشتراک‌گذاری شماره تلفن» استفاده کنید."
    )


def get_support_message() -> str:
    return (
        "💬 پشتیبانی هوشمند\n\n"
        "شما در حال چت با دستیار هوشمند ما هستید.\n"
        "هر سوالی درباره محصولات، سفارش‌ها یا قوانین فروشگاه دارید بپرسید!\n\n"
        "پیام خود را تایپ کنید یا به منوی اصلی برگردید."
    )


def get_website_message() -> str:
    return (
        "🌐 اطلاعات وب‌سایت\n\n"
        "هپاله - فروشگاه آنلاین مورد اعتماد شما\n\n"
        "📍 آدرس: فروشگاه آنلاین\n"
        "🕐 ساعت کاری: ۲۴ ساعته\n"
        "📞 پشتیبانی: از طریق همین ربات\n\n"
        "برای اطلاعات بیشتر به وب‌سایت ما مراجعه کنید."
    )


# ─── Main entry: /start ───

def handle_start(platform_name: str, token: str, chat_id: str, first_name: str = ""):
    text = get_welcome_message(first_name)
    keyboard = get_main_menu_keyboard()
    send_platform_message(platform_name, token, chat_id, text, keyboard)


# ─── Callback router ───

def handle_callback(
    platform_name: str,
    token: str,
    chat_id: str,
    callback_data: str,
    callback_query_id: str,
    first_name: str = "",
    message_id: int = None,
):
    answer_platform_callback(platform_name, token, callback_query_id)

    if callback_data in ("menu_back", "menu_main"):
        text = get_welcome_message(first_name)
        keyboard = get_main_menu_keyboard()
        if message_id:
            edit_platform_message(platform_name, token, chat_id, message_id, text, keyboard)
        else:
            send_platform_message(platform_name, token, chat_id, text, keyboard)

    elif callback_data == "menu_shop":
        text = get_shop_message()
        keyboard = get_shop_keyboard()
        if message_id:
            edit_platform_message(platform_name, token, chat_id, message_id, text, keyboard)
        else:
            send_platform_message(platform_name, token, chat_id, text, keyboard)

    elif callback_data == "menu_orders":
        text = get_orders_message()
        keyboard = get_orders_keyboard()
        if message_id:
            edit_platform_message(platform_name, token, chat_id, message_id, text, keyboard)
        else:
            send_platform_message(platform_name, token, chat_id, text, keyboard)
        if platform_name in ("TELEGRAM", "BALE"):
            send_platform_message(platform_name, token, chat_id, "\U0001f449 از دکمه زیر استفاده کنید:", build_contact_keyboard())

    elif callback_data == "menu_support":
        text = get_support_message()
        keyboard = get_support_keyboard()
        if message_id:
            edit_platform_message(platform_name, token, chat_id, message_id, text, keyboard)
        else:
            send_platform_message(platform_name, token, chat_id, text, keyboard)

    elif callback_data == "menu_website":
        text = get_website_message()
        keyboard = get_website_keyboard()
        if message_id:
            edit_platform_message(platform_name, token, chat_id, message_id, text, keyboard)
        else:
            send_platform_message(platform_name, token, chat_id, text, keyboard)

    elif callback_data.startswith("pay_order_"):
        oid = callback_data.replace("pay_order_", "")
        _send_invoice_for_specific_order(platform_name, token, chat_id, oid)

    elif callback_data.startswith("pay_card_"):
        oid = callback_data.replace("pay_card_", "")
        _show_card_to_card_info(platform_name, token, chat_id, oid)

    elif callback_data.startswith("receipt_done_"):
        oid = callback_data.replace("receipt_done_", "")
        _confirm_card_payment(platform_name, token, chat_id, oid)

    else:
        send_platform_message(platform_name, token, chat_id, "گزینه ناشناخته. لطفاً دوباره تلاش کنید.")


# ─── Phone / order-number based lookup ───

_PHONE_RE = re.compile(r"09\d{9}")
_ORDER_RE = re.compile(r"#?(\d{4,})")


def handle_order_lookup(platform_name: str, token: str, chat_id: str, text: str):
    """Look up orders by phone number or order reference, send results with pay button."""
    from apps.commerce.models import OrderSync

    phone_match = _PHONE_RE.search(text)
    order_match = _ORDER_RE.search(text)

    if phone_match:
        phone = phone_match.group(0)
        orders = OrderSync.objects.filter(
            status__customer_phone=phone
        ).order_by("-synced_at")[:10]

        if not orders:
            orders = OrderSync.objects.filter(
                status__billing_phone=phone
            ).order_by("-synced_at")[:10]

        if not orders:
            send_platform_message(
                platform_name, token, chat_id,
                f"📦 سفارشی برای شماره {phone} یافت نشد.\n\n"
                "لطفاً شماره را بررسی و دوباره تلاش کنید.",
                build_inline_keyboard([BACK_BTN]),
            )
            return

        lines = [f"📦 سفارش‌های {phone}:\n"]
        for o in orders:
            st = o.status.get("status", "نامشخص")
            product = o.status.get("product_fa", o.status.get("product", ""))
            total = o.status.get("total", "?")
            oid = o.woocommerce_order_id
            st_fa = {"pending": "در انتظار", "on-hold": "معلق", "failed": "ناموفق", "processing": "در حال پردازش", "completed": "تکمیل شده"}.get(st, st)
            lines.append(f"#{oid} | {product} | {total} ریال | {st_fa}")

        # Build keyboard with pay buttons for unpaid orders
        rows = []
        for o in orders:
            st = o.status.get("status", "")
            oid = o.woocommerce_order_id
            if st in ("pending", "on-hold", "failed"):
                rows.append([
                    {"text": f"\U0001f4b3 پرداخت آنلاین #{oid}", "callback_data": f"pay_order_{oid}"},
                    {"text": f"\U0001f4b3 کارت به کارت #{oid}", "callback_data": f"pay_card_{oid}"},
                ])
        rows.append([{"text": "\U0001f4e6 پیگیری سفارش دیگر", "callback_data": "menu_orders"}])
        rows.append(BACK_BTN)

        send_platform_message(platform_name, token, chat_id, "\n".join(lines), build_inline_keyboard(rows))
        return

    if order_match:
        oid = int(order_match.group(1))
        order = OrderSync.objects.filter(woocommerce_order_id=oid).first()
        if not order:
            send_platform_message(
                platform_name, token, chat_id,
                f"🔍 سفارش #{oid} یافت نشد.",
                build_inline_keyboard([BACK_BTN]),
            )
            return

        st = order.status.get("status", "نامشخص")
        product = order.status.get("product_fa", order.status.get("product", ""))
        total = order.status.get("total", "?")
        qty = order.status.get("quantity", 1)
        st_fa = {"pending": "در انتظار", "on-hold": "معلق", "failed": "ناموفق", "processing": "در حال پردازش", "completed": "تکمیل شده"}.get(st, st)

        rows = []
        if st in ("pending", "on-hold", "failed"):
            rows.append([
                {"text": "\U0001f4b3 پرداخت آنلاین", "callback_data": f"pay_order_{oid}"},
                {"text": "\U0001f4b3 کارت به کارت", "callback_data": f"pay_card_{oid}"},
            ])
        rows.append([{"text": "\U0001f4e6 پیگیری سفارش دیگر", "callback_data": "menu_orders"}])
        rows.append(BACK_BTN)

        send_platform_message(
            platform_name, token, chat_id,
            f"📦 سفارش #{oid}\n\n"
            f"محصول: {product}\n"
            f"تعداد: {qty}\n"
            f"مبلغ: {total} ریال\n"
            f"وضعیت: {st_fa}",
            build_inline_keyboard(rows),
        )
        return

    send_platform_message(
        platform_name, token, chat_id,
        "📦 لطفاً **شماره تلفن** (مثلاً ۰۹۱۲۱۲۳۴۵۶۷) "
        "یا **شماره سفارش** (مثلاً #۱۲۳۴) را ارسال کنید.",
        build_inline_keyboard([BACK_BTN]),
    )


# ─── Invoice sender ───

def _send_invoice_for_specific_order(platform_name: str, token: str, chat_id: str, order_id_str: str):
    from apps.commerce.models import OrderSync

    try:
        oid = int(order_id_str)
    except (ValueError, TypeError):
        send_platform_message(platform_name, token, chat_id, "❌ شماره سفارش نامعتبر است.", build_inline_keyboard([BACK_BTN]))
        return

    order = OrderSync.objects.filter(woocommerce_order_id=oid).first()
    if not order:
        send_platform_message(platform_name, token, chat_id, f"❌ سفارش #{oid} یافت نشد.", build_inline_keyboard([BACK_BTN]))
        return

    st = order.status.get("status", "")
    if st not in ("pending", "on-hold", "failed"):
        send_platform_message(platform_name, token, chat_id, f"✅ سفارش #{oid} قبلاً پرداخت شده است.", build_inline_keyboard([BACK_BTN]))
        return

    total_rial = int(float(order.status.get("total", "0")))
    if total_rial <= 0:
        total_rial = 100000

    prices = [{"label": "Total", "amount": total_rial}]
    payload = f"order_{order.woocommerce_order_id}"
    product_fa = order.status.get("product_fa", order.status.get("product", "محصول"))
    description = f"پرداخت: {product_fa}\nسفارش #{order.woocommerce_order_id}"

    provider_token = getattr(settings, "BALE_WALLET_TOKEN", "WALLET-TEST-1111111111111111")

    result = None
    try:
        if platform_name == "BALE":
            result = send_bale_invoice(
                token=token, chat_id=chat_id,
                title=f"سفارش #{order.woocommerce_order_id}",
                description=description, payload=payload,
                provider_token=provider_token, prices=prices,
            )
        elif platform_name == "TELEGRAM":
            tg_provider = getattr(settings, "TELEGRAM_PAYMENT_PROVIDER_TOKEN", "")
            if tg_provider:
                result = send_telegram_invoice(
                    token=token, chat_id=chat_id,
                    title=f"سفارش #{order.woocommerce_order_id}",
                    description=description, payload=payload,
                    provider_token=tg_provider, prices=prices, currency="IRR",
                )
            else:
                _show_card_to_card_info(platform_name, token, chat_id, order_id_str)
                return
    except Exception as e:
        logger.error(f"Invoice send exception for {platform_name} chat {chat_id}: {e}")
        result = None

    if result and result.get("ok"):
        send_platform_message(
            platform_name, token, chat_id,
            f"✅ فاکتور برای سفارش #{order.woocommerce_order_id} ارسال شد.\n"
            f"مبلغ: {total_rial:,} ریال\n\n"
            f"لطفاً پرداخت را انجام دهید.",
            build_inline_keyboard([BACK_BTN]),
        )
    else:
        logger.warning(f"Invoice send failed for {platform_name} chat {chat_id} order #{oid}: result={result}")
        send_platform_message(
            platform_name, token, chat_id,
            "❌ ارسال فاکتور ناموفق بود.\nلطفاً دوباره تلاش کنید یا با پشتیبانی تماس بگیرید.",
            build_inline_keyboard([BACK_BTN]),
        )


# ─── Card-to-card payment flow ───

_CARD_NUMBER = "6037-9972-1545-7012"
_CARD_HOLDER = "علی رضایی"
_CARD_BANK = "بانک ملی"


def _show_card_to_card_info(platform_name: str, token: str, chat_id: str, order_id_str: str):
    """Show card-to-card payment instructions and ask user to upload receipt."""
    from apps.commerce.models import OrderSync

    try:
        oid = int(order_id_str)
    except (ValueError, TypeError):
        send_platform_message(platform_name, token, chat_id, "❌ شماره سفارش نامعتبر است.", build_inline_keyboard([BACK_BTN]))
        return

    order = OrderSync.objects.filter(woocommerce_order_id=oid).first()
    if not order:
        send_platform_message(platform_name, token, chat_id, f"❌ سفارش #{oid} یافت نشد.", build_inline_keyboard([BACK_BTN]))
        return

    st = order.status.get("status", "")
    if st not in ("pending", "on-hold", "failed"):
        send_platform_message(platform_name, token, chat_id, f"✅ سفارش #{oid} قبلاً پرداخت شده است.", build_inline_keyboard([BACK_BTN]))
        return

    total_rial = int(float(order.status.get("total", "0")))
    if total_rial <= 0:
        total_rial = 100000

    total_toman = total_rial // 10

    text = (
        f"💳 **پرداخت کارت به کارت**\n\n"
        f"📦 سفارش #{oid}\n"
        f"💰 مبلغ قابل پرداخت: **{total_toman:,} تومان** ({total_rial:,} ریال)\n\n"
        f"请 به اطلاعات زیر واریز کنید:\n\n"
        f"🏦 شماره کارت:\n"
        f"`{_CARD_NUMBER}`\n\n"
        f"👤 به نام: {_CARD_HOLDER}\n"
        f"🏛 {_CARD_BANK}\n\n"
        f"پس از واریز، **رسید پرداخت** (تصویر) را در همین چت ارسال کنید.\n"
        f"مبلغ رسید باید با مبلغ سفارش مطابقت داشته باشد."
    )

    keyboard = build_inline_keyboard([
        [{"text": "✅ رسید را ارسال کردم", "callback_data": f"receipt_done_{oid}"}],
        BACK_BTN,
    ])

    send_platform_message(platform_name, token, chat_id, text, keyboard)


def _confirm_card_payment(platform_name: str, token: str, chat_id: str, order_id_str: str):
    """User clicked 'receipt sent' — prompt them to upload the receipt image."""
    text = (
        "📸 **ارسال رسید پرداخت**\n\n"
        "لطفاً تصویر رسید پرداخت (اسکرین‌شات یا عکس فیش واریزی) "
        "را در همین چت ارسال کنید.\n\n"
        "مبلغ رسید باید با مبلغ سفارش مطابقت داشته باشد."
    )
    keyboard = build_inline_keyboard([BACK_BTN])
    send_platform_message(platform_name, token, chat_id, text, keyboard)


def handle_receipt_image(platform_name: str, token: str, chat_id: str, file_id: str, platform):
    """Download receipt image, OCR it, extract amount, verify against pending order."""
    from apps.bot_engine.ocr import extract_text_from_image
    from apps.commerce.models import OrderSync

    # Find the user's latest pending order for this chat
    pending_orders = OrderSync.objects.filter(
        status__status__in=["pending", "on-hold", "failed"],
    ).order_by("-synced_at")[:10]

    # Try to match by chat context — look for any pending order
    # In production you'd store the active order_id in session/Redis
    order = None
    for o in pending_orders:
        # Check if this order's phone matches the chat context
        # For now, use the most recent pending order
        order = o
        break

    if not order:
        send_platform_message(
            platform_name, token, chat_id,
            "❌ سفارش در انتظار پرداختی یافت نشد.\nلطفاً ابتدا سفارش خود را انتخاب کنید.",
            build_inline_keyboard([BACK_BTN]),
        )
        return

    total_rial = int(float(order.status.get("total", "0")))
    oid = order.woocommerce_order_id

    # Download the image
    image_bytes = download_bot_file(platform_name, token, file_id)
    if not image_bytes:
        send_platform_message(
            platform_name, token, chat_id,
            "❌ دریافت تصویر ناموفق بود. لطفاً دوباره ارسال کنید.",
            build_inline_keyboard([BACK_BTN]),
        )
        return

    # OCR the image
    extracted_text = extract_text_from_image(image_bytes)
    if not extracted_text:
        send_platform_message(
            platform_name, token, chat_id,
            "❌ متنی از تصویر استخراج نشد.\nلطفاً تصویر واضح‌تری ارسال کنید.",
            build_inline_keyboard([BACK_BTN]),
        )
        return

    # Try to extract amount from OCR text
    amount = _extract_amount_from_text(extracted_text)

    if amount is None:
        send_platform_message(
            platform_name, token, chat_id,
            f"❌ مبلغ در رسید شناسایی نشد.\n\n"
            f"متن استخراج شده:\n```\n{extracted_text[:500]}\n```\n\n"
            f"لطفاً تصویر واضح‌تری ارسال کنید.",
            build_inline_keyboard([BACK_BTN]),
        )
        return

    # Verify amount matches order total
    if abs(amount - total_rial) <= 1000:  # Allow 1000 rial tolerance
        # Payment confirmed — update order status
        order.status["status"] = "processing"
        order.status["payment_method"] = "card_to_card"
        order.status["receipt_ocr"] = extracted_text[:500]
        order.save()

        send_platform_message(
            platform_name, token, chat_id,
            f"✅ **پرداخت تأیید شد!**\n\n"
            f"📦 سفارش #{oid}\n"
            f"💰 مبلغ پرداختی: {amount:,} ریال\n"
            f"📋 وضعیت: در حال پردازش\n\n"
            f"سفارش شما به زودی پردازش خواهد شد.",
            build_inline_keyboard([BACK_BTN]),
        )
    else:
        send_platform_message(
            platform_name, token, chat_id,
            f"❌ **مبلغ مطابقت ندارد**\n\n"
            f"مبلغ سفارش: {total_rial:,} ریال\n"
            f"مبلغ رسید: {amount:,} ریال\n\n"
            f"لطفاً رسید صحیح را ارسال کنید.",
            build_inline_keyboard([BACK_BTN]),
        )


def _extract_amount_from_text(text: str) -> int | None:
    """Extract a monetary amount (IRR) from OCR text. Supports Persian digits."""
    from apps.bot_engine.routing import normalize_persian_digits

    text = normalize_persian_digits(text)

    # Common patterns: "1,234,567 ریال" or "1234567" or "1.234.567"
    patterns = [
        r"(\d[\d,\.]+)\s*ریال",
        r"(\d[\d,\.]+)\s*تومان",
        r"مبلغ[:\s]*(\d[\d,\.]+)",
        r"مبلغ پرداختی[:\s]*(\d[\d,\.]+)",
        r"共计[:\s]*(\d[\d,\.]+)",
        r"(\d{4,}[\d,\.]*)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            raw = match.group(1).replace(",", "").replace(".", "")
            try:
                amount = int(raw)
                # If amount looks like tomans (too small), convert to rials
                if amount < 100000:
                    amount = amount * 10
                return amount
            except ValueError:
                continue
    return None


# ─── RAG knowledge base search ───

def _search_knowledge_base(query: str, limit: int = 3) -> list:
    """Search knowledge base by keyword matching. Returns list of relevant entries."""
    try:
        from apps.bot_engine.models import KnowledgeBase
        results = []
        query_lower = query.lower()
        words = [w for w in re.split(r"\s+", query_lower) if len(w) >= 2]
        if not words:
            return results

        entries = KnowledgeBase.objects.filter(is_active=True)
        for entry in entries:
            score = 0
            searchable = f"{entry.title} {entry.content} {entry.keywords}".lower()
            for word in words:
                if word in searchable:
                    score += 1
            if score > 0:
                results.append((score, entry))
        results.sort(key=lambda x: x[0], reverse=True)
        return [entry for _, entry in results[:limit]]
    except Exception as e:
        logger.warning(f"KB search failed: {e}")
        return []


# ─── AI support: rule-based → RAG → AI fallback ───

def generate_ai_response(user_text: str, conversation_history: list = None) -> str:
    text_lower = user_text.strip().lower()

    for rule in _RULES:
        if any(kw in text_lower for kw in rule["keywords"]):
            return rule["reply"]

    # RAG: search knowledge base for relevant content
    kb_entries = _search_knowledge_base(user_text)
    kb_context = ""
    if kb_entries:
        kb_parts = []
        for entry in kb_entries:
            kb_parts.append(f"--- {entry.title} ---\n{entry.content}")
        kb_context = "\n\n".join(kb_parts)

    api_key = getattr(settings, "OPENROUTER_API_KEY", "")
    if not api_key:
        if kb_context:
            return (
                "بر اساس اطلاعات موجود:\n\n"
                f"{kb_context}\n\n"
                "⚠️ من یک **دستیار فروش** هستم و فقط در این زمینه‌ها می‌توانم کمک کنم.\n"
                "برای سوالات بیشتر، لطفاً با پشتیبانی تماس بگیرید."
            )
        return (
            "من یک **دستیار فروش** هستم و فقط در این موارد می‌تونم کمک کنم:\n\n"
            "• محصولات و قیمت‌ها\n"
            "• پیگیری سفارش\n"
            "• روش‌های پرداخت\n"
            "• اطلاعات وب‌سایت\n\n"
            "لطفاً سوال خود را در این زمینه‌ها مطرح کنید.\n"
            "برای سایر سوالات، از وب‌سایت ما دیدن کنید یا با پشتیبانی تماس بگیرید."
        )

    system_prompt = (
        "شما یک **دستیار فروش** برای فروشگاه آنلاین هپاله هستید. "
        "شما فقط در این زمینه‌ها می‌توانید کمک کنید: محصولات و قیمت‌ها، پیگیری سفارش، روش‌های پرداخت، اطلاعات وب‌سایت. "
        "به مشتریان در مورد سوالات فروشگاه پاسخ بدهید. "
        "به طور خلاصه و مفید پاسخ دهید. مؤدب و حرفه‌ای باشید. "
        "اگر سوال کاربر مربوط به فروشگاه نیست، مؤدبانه بگویید که شما فقط دستیار فروش هستید و فقط در این زمینه‌ها می‌توانید کمک کنید. "
        "آنها را به وب‌سایت یا تیم پشتیبانی هدایت کنید.\n"
        "همیشه به فارسی پاسخ بده."
    )
    if kb_context:
        system_prompt += f"\n\nاطلاعات مرتبط از پایگاه دانش:\n{kb_context}"

    messages = [{"role": "system", "content": system_prompt}]

    if conversation_history:
        for msg in conversation_history[-20:]:
            role = "user" if msg.get("role") == "CUSTOMER" else "assistant"
            messages.append({"role": role, "content": msg.get("content", "")})

    messages.append({"role": "user", "content": user_text})

    try:
        resp = requests.post(
            settings.OPENROUTER_BASE_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Referer": WEBSITE_URL,
                "X-Title": "Hapale Store Bot",
            },
            json={
                "model": settings.OPENROUTER_MODEL,
                "messages": messages,
                "max_tokens": 500,
                "temperature": 0.7,
            },
            timeout=30,
        )
        if resp.status_code != 200:
            logger.error(f"OpenRouter API error {resp.status_code}: {resp.text[:500]}")
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        logger.error(f"OpenRouter API call failed: {e}")
        if kb_context:
            return (
                "بر اساس اطلاعات موجود:\n\n"
                f"{kb_context}\n\n"
                "⚠️ من یک **دستیار فروش** هستم.\n"
                "برای سوالات بیشتر، لطفاً با پشتیبانی تماس بگیرید."
            )
        return (
            "⚠️ من یک **دستیار فروش** هستم و فقط در این زمینه‌ها می‌توانم کمک کنم.\n\n"
            "متأسفانه در حال حاضر امکان پردازش درخواست شما وجود ندارد.\n"
            "لطفاً دوباره تلاش کنید یا از وب‌سایت ما دیدن کنید."
        )


# ─── Payment handlers ───

def handle_pre_checkout(platform_name: str, token: str, pre_checkout_query_id: str):
    answer_pre_checkout(platform_name, token, pre_checkout_query_id, ok=True)


def handle_successful_payment(platform_name: str, token: str, chat_id: str, payment: dict):
    total = payment.get("total_amount", 0)
    currency = payment.get("currency", "IRR")
    payload = payment.get("invoice_payload", "")

    order_id = ""
    if payload.startswith("order_"):
        order_id = payload.replace("order_", "").replace("_bale", "")

    text = (
        f"✅ پرداخت موفق!\n\n"
        f"مبلغ: {total:,} {currency}\n"
    )
    if order_id:
        text += f"سفارش: #{order_id}\n"
    text += "\nاز خرید شما متشکریم! سفارش شما در حال پردازش است."

    send_platform_message(platform_name, token, chat_id, text, build_inline_keyboard([BACK_BTN]))
