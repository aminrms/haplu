from celery import shared_task
from django.utils import timezone
import logging
import re

from apps.bot_engine.models import UnifiedMessage, Platform, WebhookLog
from apps.ai_support.models import Conversation, ChatMessage
from apps.bot_engine.routing import route_message, extract_order_reference, normalize_persian_digits
from apps.bot_engine.utils import send_platform_message, edit_platform_message, build_remove_keyboard, build_inline_keyboard
from apps.bot_engine.handler import (
    handle_start,
    handle_callback,
    handle_pre_checkout,
    handle_successful_payment,
    handle_order_lookup,
    generate_ai_response,
    handle_receipt_image,
    BACK_BTN,
)

logger = logging.getLogger(__name__)

_PHONE_RE = re.compile(r"09\d{9}")


@shared_task(bind=True, max_retries=3)
def process_unified_message(self, message_id):
    try:
        message = UnifiedMessage.objects.get(id=message_id)
    except UnifiedMessage.DoesNotExist:
        logger.error(f"UnifiedMessage {message_id} not found")
        return

    entities = message.entities or {}
    is_callback = entities.get("is_callback", False)
    is_pre_checkout = entities.get("is_pre_checkout", False)
    is_successful_payment = entities.get("is_successful_payment", False)
    is_contact = entities.get("is_contact", False)
    is_photo = entities.get("is_photo", False)

    if is_callback:
        handle_callback_message.delay(message_id)
    elif is_pre_checkout:
        handle_pre_checkout_message.delay(message_id)
    elif is_successful_payment:
        handle_successful_payment_message.delay(message_id)
    elif is_photo:
        handle_photo_message.delay(message_id)
    elif is_contact:
        handle_commerce_message.delay(message_id)
    else:
        text_normalized = normalize_persian_digits(message.text.strip())
        if text_normalized.lower() in ("/start", "start"):
            handle_start_message.delay(message_id)
        else:
            route = route_message(message.text)
            if route == "commerce":
                handle_commerce_message.delay(message_id)
            else:
                handle_ai_message.delay(message_id)

    message.processed = True
    message.save()


@shared_task(bind=True, max_retries=3)
def handle_start_message(self, message_id):
    try:
        message = UnifiedMessage.objects.get(id=message_id)
    except UnifiedMessage.DoesNotExist:
        logger.error(f"UnifiedMessage {message_id} not found for start")
        return

    platform = message.platform
    if not isinstance(platform, Platform):
        return

    first_name = (message.entities or {}).get("from", {}).get("first_name", "")
    handle_start(platform.name, platform.bot_token, message.chat_id, first_name)
    logger.info(f"Start menu sent to chat {message.chat_id}")


@shared_task(bind=True, max_retries=3)
def handle_callback_message(self, message_id):
    try:
        message = UnifiedMessage.objects.get(id=message_id)
    except UnifiedMessage.DoesNotExist:
        logger.error(f"UnifiedMessage {message_id} not found for callback")
        return

    platform = message.platform
    if not isinstance(platform, Platform):
        return

    entities = message.entities or {}
    callback_data = message.text
    callback_query_id = entities.get("callback_query_id", "")
    first_name = entities.get("from", {}).get("first_name", "")
    msg_id = entities.get("message_id")

    handle_callback(
        platform.name,
        platform.bot_token,
        message.chat_id,
        callback_data,
        callback_query_id,
        first_name,
        message_id=msg_id,
    )
    logger.info(f"Callback '{callback_data}' handled for chat {message.chat_id}")


@shared_task(bind=True, max_retries=3)
def handle_commerce_message(self, message_id):
    try:
        message = UnifiedMessage.objects.get(id=message_id)
    except UnifiedMessage.DoesNotExist:
        logger.error(f"UnifiedMessage {message_id} not found for commerce routing")
        return

    platform = message.platform
    if not isinstance(platform, Platform):
        return

    from apps.bot_engine.handler import (
        get_shop_message, get_shop_keyboard,
        get_orders_message, get_orders_keyboard,
        get_support_message, get_support_keyboard,
        get_website_message, get_website_keyboard,
        get_main_menu_keyboard, get_welcome_message,
        BACK_BTN,
    )

    text = normalize_persian_digits(message.text.strip())
    is_contact = (message.entities or {}).get("is_contact", False)

    # Remove the contact reply keyboard now
    if is_contact and platform.bot_token:
        send_platform_message(platform.name, platform.bot_token, message.chat_id, "\u2714", build_remove_keyboard())

    # Contact shared → normalize phone and look up
    if is_contact:
        phone = text
        if phone.startswith("+98"):
            phone = "0" + phone[3:]
        elif phone.startswith("98") and len(phone) > 10:
            phone = "0" + phone[2:]
        elif phone.startswith("0"):
            pass  # already correct
        handle_order_lookup(platform.name, platform.bot_token, message.chat_id, phone)
        return

    # Phone number → order lookup
    if _PHONE_RE.search(text):
        handle_order_lookup(platform.name, platform.bot_token, message.chat_id, text)
        return

    # Order reference → order lookup
    order_ref = extract_order_reference(text)
    if order_ref:
        handle_order_lookup(platform.name, platform.bot_token, message.chat_id, text)
        return

    # Commerce keyword responses
    text_lower = text.lower()
    if any(kw in text for kw in ["قیمت", "هزینه", "چنده", "price", "cost"]):
        from apps.bot_engine.handler import SHOP_URL
        send_platform_message(
            platform.name, platform.bot_token, message.chat_id,
            "💰 قیمت محصولات\n\n"
            f"برای مشاهده قیمت‌های به‌روز به فروشگاه مراجعه کنید:\n{SHOP_URL}\n\n"
            "یا محصول خاصی مدنظرتان هست؟ بفرمایید تا راهنمایی کنم.",
            build_inline_keyboard([BACK_BTN]),
        )
        return

    if any(kw in text for kw in ["محصول", "کاتالوگ", "product", "catalog"]):
        from apps.bot_engine.handler import SHOP_URL
        send_platform_message(
            platform.name, platform.bot_token, message.chat_id,
            "🛍️ محصولات ما\n\n"
            f"برای مشاهده کاتالوگ کامل محصولات به فروشگاه مراجعه کنید:\n{SHOP_URL}",
            build_inline_keyboard([BACK_BTN]),
        )
        return

    if any(kw in text for kw in ["پرداخت", "کارت", "کیف پول", "payment", "pay"]):
        send_platform_message(
            platform.name, platform.bot_token, message.chat_id,
            "💳 روش‌های پرداخت\n\n"
            "• پرداخت آنلاین از طریق فاکتور\n"
            "• کارت به کارت (رسید تصویری)\n\n"
            "برای پرداخت، شماره سفارش یا شماره تلفن خود را ارسال کنید.",
            build_inline_keyboard([BACK_BTN]),
        )
        return

    if any(kw in text for kw in ["ارسال", "تحویل", "shipping", "delivery"]):
        send_platform_message(
            platform.name, platform.bot_token, message.chat_id,
            "📦 ارسال و تحویل\n\n"
            "ارسال سفارشات طی ۱-۳ روز کاری انجام می‌شود.\n"
            "برای پیگیری وضعیت ارسال، شماره سفارش را بفرستید.",
            build_inline_keyboard([BACK_BTN]),
        )
        return

    # Generic commerce response
    response_text = (
        "\U0001f4e6 پیگیری سفارش\n\n"
        "لطفاً **شماره تلفن** خود را ارسال کنید "
        "یا **شماره سفارش** (مثلاً #۱۲۳۴) را تایپ کنید.\n\n"
        "یا از منوی زیر گزینه مورد نظر را انتخاب کنید:"
    )
    send_platform_message(platform.name, platform.bot_token, message.chat_id, response_text, build_inline_keyboard([
        [{"text": "\U0001f6d2 فروشگاه", "url": "https://hapale.ir/shop"}],
        [{"text": "\U0001f519 بازگشت به منو", "callback_data": "menu_back"}],
    ]))


@shared_task(bind=True, max_retries=3)
def handle_photo_message(self, message_id):
    """Handle photo/image messages — used for receipt OCR in card-to-card payments."""
    try:
        message = UnifiedMessage.objects.get(id=message_id)
    except UnifiedMessage.DoesNotExist:
        logger.error(f"UnifiedMessage {message_id} not found for photo")
        return

    platform = message.platform
    if not isinstance(platform, Platform):
        return

    entities = message.entities or {}
    file_id = entities.get("file_id", "")
    photo_sizes = entities.get("photo", [])

    # Get the largest photo
    if photo_sizes and isinstance(photo_sizes, list):
        file_id = photo_sizes[-1].get("file_id", "") if isinstance(photo_sizes[-1], dict) else ""

    if not file_id:
        send_platform_message(platform.name, platform.bot_token, message.chat_id,
                             "❌ تصویر دریافت نشد. لطفاً دوباره ارسال کنید.", build_inline_keyboard([BACK_BTN]))
        return

    handle_receipt_image(platform.name, platform.bot_token, message.chat_id, file_id, platform)


@shared_task(bind=True, max_retries=3)
def handle_ai_message(self, message_id):
    try:
        message = UnifiedMessage.objects.get(id=message_id)
    except UnifiedMessage.DoesNotExist:
        logger.error(f"UnifiedMessage {message_id} not found for AI routing")
        return

    platform = message.platform
    if not isinstance(platform, Platform):
        return

    platform_name = platform.name
    user_text = message.text.strip()

    conversation = Conversation.objects.filter(
        platform=platform_name,
        bot_chat_id=message.chat_id,
        is_active=True,
    ).first()

    if not conversation:
        conversation = Conversation.objects.create(
            platform=platform_name,
            bot_chat_id=message.chat_id,
            merchant_domain=(message.entities or {}).get("merchant_domain", "unknown"),
        )

    ChatMessage.objects.create(
        conversation=conversation,
        role="CUSTOMER",
        content=user_text,
        entities=message.entities,
    )

    history = list(
        ChatMessage.objects.filter(conversation=conversation)
        .order_by("created_at")
        .values("role", "content")[:20]
    )

    response_text = generate_ai_response(user_text, history)

    ChatMessage.objects.create(
        conversation=conversation,
        role="ASSISTANT",
        content=response_text,
    )

    if platform.bot_token:
        send_platform_message(
            platform_name, platform.bot_token, message.chat_id,
            response_text, build_inline_keyboard([BACK_BTN]),
        )
    else:
        logger.error(f"Cannot send reply: platform {platform_name} has no bot_token configured")

    logger.info(f"AI response sent for conversation {conversation.id}")


@shared_task(bind=True, max_retries=3)
def dispatch_notification(self, merchant_domain, message_text, platforms):
    from apps.bot_engine.models import Platform, UnifiedMessage
    count = 0
    for platform_name in platforms:
        try:
            platform = Platform.objects.get(name=platform_name.upper(), is_active=True)
        except Platform.DoesNotExist:
            continue
        UnifiedMessage.objects.create(
            platform=platform,
            chat_id="broadcast",
            user_id="admin",
            text=message_text,
            processed=True,
            entities={"merchant_domain": merchant_domain},
        )
        count += 1
    logger.info(f"Notification dispatched to {count}/{len(platforms)} platforms for {merchant_domain}")


@shared_task
def expire_pending_licenses():
    from apps.licensing.models import LicenseKey
    expired = LicenseKey.objects.filter(
        status="ACTIVE",
        expires_at__lt=timezone.now(),
    )
    count = expired.update(status="EXPIRED")
    logger.info(f"Expired {count} license keys")


@shared_task
def sync_merchant_orders():
    from apps.commerce.models import OrderSync
    count = OrderSync.objects.filter(
        synced_at__lt=timezone.now().replace(hour=0, minute=0, second=0),
    ).count()
    logger.info(f"Order sync check completed, {count} orders eligible for resync")


@shared_task
def cleanup_old_logs():
    from apps.bot_engine.models import WebhookLog
    cutoff = timezone.now() - timezone.timedelta(days=30)
    count, _ = WebhookLog.objects.filter(received_at__lt=cutoff).delete()
    logger.info(f"Cleaned up {count} old webhook log entries")


@shared_task(bind=True, max_retries=3)
def handle_pre_checkout_message(self, message_id):
    try:
        message = UnifiedMessage.objects.get(id=message_id)
    except UnifiedMessage.DoesNotExist:
        logger.error(f"UnifiedMessage {message_id} not found for pre_checkout")
        return

    platform = message.platform
    if not isinstance(platform, Platform):
        return

    pre_checkout_query_id = (message.entities or {}).get("pre_checkout_query_id", "")
    if pre_checkout_query_id:
        handle_pre_checkout(platform.name, platform.bot_token, pre_checkout_query_id)
        logger.info(f"Pre-checkout answered on {platform.name} for query {pre_checkout_query_id}")


@shared_task(bind=True, max_retries=3)
def handle_successful_payment_message(self, message_id):
    try:
        message = UnifiedMessage.objects.get(id=message_id)
    except UnifiedMessage.DoesNotExist:
        logger.error(f"UnifiedMessage {message_id} not found for successful_payment")
        return

    platform = message.platform
    if not isinstance(platform, Platform):
        return

    payment = (message.entities or {}).get("successful_payment", {})
    handle_successful_payment(platform.name, platform.bot_token, message.chat_id, payment)
    logger.info(f"Successful payment notification sent on {platform.name} for chat {message.chat_id}")
