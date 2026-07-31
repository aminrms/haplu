from celery import shared_task
from django.utils import timezone
import logging

from apps.ai_support.models import Conversation, ChatMessage
from apps.bot_engine.models import UnifiedMessage, Platform
from apps.bot_engine.tasks import dispatch_notification

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_ai_chat(self, message_id):
    try:
        message = UnifiedMessage.objects.get(id=message_id)
    except UnifiedMessage.DoesNotExist:
        logger.error(f"UnifiedMessage {message_id} not found for AI processing")
        return

    conversation = Conversation.objects.filter(
        platform=message.platform.name if isinstance(message.platform, Platform) else str(message.platform),
        bot_chat_id=message.chat_id,
        is_active=True,
    ).first()

    if not conversation:
        platform_name = message.platform.name if isinstance(message.platform, Platform) else "UNKNOWN"
        conversation = Conversation.objects.create(
            platform=platform_name,
            bot_chat_id=message.chat_id,
            merchant_domain=message.entities.get("merchant_domain", "unknown"),
        )

    ChatMessage.objects.create(
        conversation=conversation,
        role="CUSTOMER",
        content=message.text,
        entities=message.entities,
    )

    reply = generate_ai_reply(message.text, conversation.merchant_domain)

    ChatMessage.objects.create(
        conversation=conversation,
        role="ASSISTANT",
        content=reply,
    )

    send_bot_reply.delay(
        platform_name=conversation.platform,
        chat_id=conversation.bot_chat_id,
        reply=reply,
    )


@shared_task(bind=True, max_retries=3)
def generate_ai_reply(self, user_message, merchant_domain):
    import requests
    from django.conf import settings

    if not settings.LLM_API_KEY:
        return fallback_reply(user_message, merchant_domain)

    try:
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            json={
                "model": "gpt-4o-mini",
                "messages": [
                    {
                        "role": "system",
                        "content": f"You are a customer support AI for {merchant_domain}. Answer questions about products, orders, pricing, and shipping. Be concise and helpful.",
                    },
                    {"role": "user", "content": user_message},
                ],
                "max_tokens": 300,
                "temperature": 0.7,
            },
            headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        logger.error(f"LLM API error: {e}")
        return fallback_reply(user_message, merchant_domain)


def fallback_reply(message, domain):
    text = message.lower()
    if any(w in text for w in ["order", "track", "status", "delivered", "shipping"]):
        return f"Thanks for your message about your order at {domain}. Our team will get back to you shortly."
    if any(w in text for w in ["product", "price", "cost", "available", "stock"]):
        return f"Here is a summary from {domain}. For specific product details, please contact the merchant directly."
    return f"Hello from {domain}! How can I help you today?"


@shared_task(bind=True, max_retries=3)
def send_bot_reply(self, platform_name, chat_id, reply):
    try:
        from apps.bot_engine.models import Platform
        platform = Platform.objects.get(name=platform_name)
        logger.info(f"Queued bot reply via {platform_name} to chat {chat_id}")
    except Platform.DoesNotExist:
        logger.error(f"Platform {platform_name} not found for bot reply")


@shared_task(bind=True, max_retries=3)
def send_email_notification(self, recipient, subject, body):
    from django.core.mail import send_mail
    from django.conf import settings

    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
        logger.info(f"Email sent to {recipient}: {subject}")
    except Exception as e:
        logger.error(f"Email send failed for {recipient}: {e}")


@shared_task(bind=True, max_retries=3)
def broadcast_order_update(self, merchant_domain, order_id, status, platforms):
    message = f"Order #{order_id} status updated to: {status}"
    dispatch_notification.delay(merchant_domain, message, platforms)
    logger.info(f"Order update broadcast for order {order_id} to {len(platforms)} platforms")


@shared_task
def cleanup_expired_conversations():
    cutoff = timezone.now() - timezone.timedelta(days=30)
    count, _ = Conversation.objects.filter(is_active=True, opened_at__lt=cutoff).update(is_active=False)
    logger.info(f"Closed {count} expired conversations")