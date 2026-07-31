from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework import status
from django.utils import timezone
from uuid import uuid4
import logging

from celery import shared_task
import logging

from apps.ai_support.models import Conversation, ChatMessage, NotificationTemplate, NotificationDispatch
from apps.ai_support.serializers import (
    AIChatRequestSerializer,
    AIChatResponseSerializer,
    ConversationSerializer,
    ChatMessageSerializer,
    NotificationTemplateSerializer,
    NotificationDispatchSerializer,
    NotificationSendSerializer,
)


class AIChatView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AIChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        message = data["message"]
        merchant_domain = data["merchant_domain"]
        platform = data["platform"]
        chat_id = data["chat_id"]

        conversation = Conversation.objects.filter(
            platform=platform,
            bot_chat_id=chat_id,
            merchant_domain=merchant_domain,
            is_active=True,
        ).first()

        if not conversation:
            conversation = Conversation.objects.create(
                user=request.user,
                platform=platform,
                bot_chat_id=chat_id,
                merchant_domain=merchant_domain,
            )

        ChatMessage.objects.create(
            conversation=conversation,
            role="CUSTOMER",
            content=message,
        )

        reply = self._get_ai_reply(message, merchant_domain)

        ChatMessage.objects.create(
            conversation=conversation,
            role="ASSISTANT",
            content=reply,
        )

        return Response(
            AIChatResponseSerializer({
                "reply": reply,
                "conversation_id": str(conversation.id),
                "handled": True,
            }).data,
        )

    def _get_ai_reply(self, message, merchant_domain):
        from django.conf import settings
        if settings.LLM_API_KEY:
            return self._call_llm(message, merchant_domain)
        return self._fallback_reply(message, merchant_domain)

    def _call_llm(self, message, merchant_domain):
        import requests
        from django.conf import settings
        headers = {"Authorization": f"Bearer {settings.LLM_API_KEY}"}
        payload = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": f"You are a commerce support assistant for {merchant_domain}. Answer questions about products, orders, and shipping."},
                {"role": "user", "content": message},
            ],
            "max_tokens": 500,
        }
        try:
            resp = requests.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers, timeout=15)
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception:
            return self._fallback_reply(message, merchant_domain)

    def _fallback_reply(self, message, merchant_domain):
        lower = message.lower()
        if any(w in lower for w in ["order", "tracking", "ship", "deliver"]):
            return f"Thanks for reaching out about your order at {merchant_domain}. Our team will respond shortly."
        if any(w in lower for w in ["product", "price", "cost", "availability"]):
            return f"Here is a summary from {merchant_domain}. Contact the merchant directly for specific product details."
        return f"Hello! This is the AI assistant for {merchant_domain}. How can I help you today?"


class ConversationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            conversation = Conversation.objects.get(id=pk, user=request.user)
        except Conversation.DoesNotExist:
            return Response({"error": "conversation not found"}, status=status.HTTP_404_NOT_FOUND)

        messages = conversation.messages.order_by("created_at")
        msg_serializer = ChatMessageSerializer(messages, many=True)
        conv_serializer = ConversationSerializer(conversation)

        return Response({
            "conversation": conv_serializer.data,
            "messages": msg_serializer.data,
        })


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from apps.ai_support.models import NotificationDispatch
        dispatches = NotificationDispatch.objects.filter(
            merchant_domain=request.query_params.get("domain", ""),
        ).order_by("-created_at")[:50]
        serializer = NotificationDispatchSerializer(dispatches, many=True)
        return Response(serializer.data)


class NotificationSendView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = NotificationSendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        dispatch = NotificationDispatch.objects.create(
            merchant_domain=data["merchant_domain"],
            recipient=data["recipient"],
            subject=data["subject"],
            body=data["body"],
            platforms_sent=data["platforms"],
            status="PENDING",
        )

        platforms = data["platforms"]
        for platform_name in platforms:
            send_notification_to_platform.delay(
                platform_name=platform_name,
                chat_id=data["recipient"],
                message=data["body"],
            )

        dispatch.status = "SENT"
        dispatch.sent_at = timezone.now()
        dispatch.save()

        return Response(
            NotificationDispatchSerializer(dispatch).data,
            status=status.HTTP_201_CREATED,
        )


@shared_task(bind=True, max_retries=3)
def send_notification_to_platform(platform_name, chat_id, message):
    logger = logging.getLogger(__name__)
    from apps.bot_engine.models import Platform
    try:
        platform = Platform.objects.get(name=platform_name.upper(), is_active=True)
    except Platform.DoesNotExist:
        logger.warning(f"Platform {platform_name} not found for notification")
        return
    logger.info(f"Notification dispatched to {platform_name} chat {chat_id}")