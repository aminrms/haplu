"""Bot engine webhook handlers, unified message normalization, and internal plugin endpoints."""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAdminUser
import hashlib
import json
import logging

from django.utils import timezone

from apps.bot_engine.models import Platform, UnifiedMessage, WebhookLog
from apps.bot_engine.tasks import process_unified_message

logger = logging.getLogger(__name__)


def _normalize(platform_name, payload):
    if platform_name == "TELEGRAM":
        # ── pre_checkout_query ──
        pcq = payload.get("pre_checkout_query")
        if pcq:
            from_user = pcq.get("from") or {}
            return {
                "external_message_id": str(pcq.get("id", "")),
                "chat_id": str(from_user.get("id", "")),
                "user_id": str(from_user.get("id", "")),
                "text": "pre_checkout",
                "entities": {
                    "is_pre_checkout": True,
                    "pre_checkout_query_id": pcq.get("id"),
                    "from": from_user,
                },
            }
        # ── message.successful_payment ──
        msg = payload.get("message") or {}
        sp = msg.get("successful_payment")
        if sp:
            from_user = msg.get("from") or {}
            chat = msg.get("chat") or {}
            return {
                "external_message_id": str(msg.get("message_id", "")),
                "chat_id": str(chat.get("id", "")),
                "user_id": str(from_user.get("id", "")),
                "text": "payment_success",
                "entities": {
                    "is_successful_payment": True,
                    "successful_payment": sp,
                    "from": from_user,
                },
            }
        # ── contact shared ──
        contact = msg.get("contact")
        if contact:
            phone = contact.get("phone_number", "")
            from_user = msg.get("from") or {}
            chat = msg.get("chat") or {}
            return {
                "external_message_id": str(msg.get("message_id", "")),
                "chat_id": str(chat.get("id", "")),
                "user_id": str(from_user.get("id", "")),
                "text": phone,
                "entities": {"from": from_user, "is_contact": True},
            }
        # ── photo (for receipt OCR) ──
        photo = msg.get("photo")
        if photo:
            from_user = msg.get("from") or {}
            chat = msg.get("chat") or {}
            return {
                "external_message_id": str(msg.get("message_id", "")),
                "chat_id": str(chat.get("id", "")),
                "user_id": str(from_user.get("id", "")),
                "text": "photo",
                "entities": {"from": from_user, "is_photo": True, "photo": photo, "message_id": msg.get("message_id")},
            }
        # ── document/image (Bale sends images as document) ──
        doc = msg.get("document")
        if doc:
            mime = doc.get("mime_type", "")
            if mime.startswith("image/"):
                from_user = msg.get("from") or {}
                chat = msg.get("chat") or {}
                file_id = doc.get("file_id", "")
                return {
                    "external_message_id": str(msg.get("message_id", "")),
                    "chat_id": str(chat.get("id", "")),
                    "user_id": str(from_user.get("id", "")),
                    "text": "photo",
                    "entities": {"from": from_user, "is_photo": True, "photo": [{"file_id": file_id}], "message_id": msg.get("message_id")},
                }
        # ── callback_query ──
        cbq = payload.get("callback_query")
        if cbq:
            cbq_msg = cbq.get("message") or {}
            from_user = cbq.get("from") or {}
            chat = cbq_msg.get("chat") or {}
            return {
                "external_message_id": str(cbq.get("id", "")),
                "chat_id": str(chat.get("id", "")),
                "user_id": str(from_user.get("id", "")),
                "text": cbq.get("data", ""),
                "entities": {
                    "is_callback": True,
                    "callback_query_id": cbq.get("id"),
                    "message_id": cbq_msg.get("message_id"),
                    "from": from_user,
                },
            }
        # ── plain message ──
        chat = msg.get("chat") or {}
        from_user = msg.get("from") or {}
        return {
            "external_message_id": str(msg.get("message_id", "")),
            "chat_id": str(chat.get("id", "")),
            "user_id": str(from_user.get("id", "")),
            "text": msg.get("text", "") or "",
            "entities": {"from": from_user},
        }

    if platform_name == "BALE":
        # ── pre_checkout_query ──
        pcq = payload.get("pre_checkout_query")
        if pcq:
            from_user = pcq.get("from") or {}
            return {
                "external_message_id": str(pcq.get("id", "")),
                "chat_id": str(from_user.get("id", "") or from_user.get("user_id", "")),
                "user_id": str(from_user.get("id", "") or from_user.get("user_id", "")),
                "text": "pre_checkout",
                "entities": {
                    "is_pre_checkout": True,
                    "pre_checkout_query_id": pcq.get("id"),
                    "from": from_user,
                },
            }
        # ── message.successful_payment ──
        msg = payload.get("message") or {}
        sp = msg.get("successful_payment")
        if sp:
            from_user = msg.get("from") or {}
            chat = msg.get("chat") or {}
            return {
                "external_message_id": str(msg.get("message_id", "")),
                "chat_id": str(chat.get("id", "") or msg.get("chat_id", "")),
                "user_id": str(from_user.get("id", "") or from_user.get("user_id", "")),
                "text": "payment_success",
                "entities": {
                    "is_successful_payment": True,
                    "successful_payment": sp,
                    "from": from_user,
                },
            }
        # ── contact shared ──
        contact = msg.get("contact")
        if contact:
            phone = contact.get("phone_number", "")
            from_user = msg.get("from") or {}
            user = payload.get("user") or from_user
            return {
                "external_message_id": str(msg.get("message_id", "")),
                "chat_id": str(msg.get("chat_id", "") or (msg.get("chat") or {}).get("id", "")),
                "user_id": str(user.get("user_id", "") or user.get("id", "")),
                "text": phone,
                "entities": {"from": user, "is_contact": True},
            }
        # ── photo (for receipt OCR) ──
        photo = msg.get("photo")
        if photo:
            from_user = msg.get("from") or {}
            user = payload.get("user") or from_user
            return {
                "external_message_id": str(msg.get("message_id", "")),
                "chat_id": str(msg.get("chat_id", "") or (msg.get("chat") or {}).get("id", "")),
                "user_id": str(user.get("user_id", "") or user.get("id", "")),
                "text": "photo",
                "entities": {"from": user, "is_photo": True, "photo": photo, "message_id": msg.get("message_id")},
            }
        # ── document/image (Bale sends images as document) ──
        doc = msg.get("document")
        if doc:
            mime = doc.get("mime_type", "")
            if mime.startswith("image/"):
                from_user = msg.get("from") or {}
                user = payload.get("user") or from_user
                file_id = doc.get("file_id", "")
                return {
                    "external_message_id": str(msg.get("message_id", "")),
                    "chat_id": str(msg.get("chat_id", "") or (msg.get("chat") or {}).get("id", "")),
                    "user_id": str(user.get("user_id", "") or user.get("id", "")),
                    "text": "photo",
                    "entities": {"from": user, "is_photo": True, "photo": [{"file_id": file_id}], "message_id": msg.get("message_id")},
                }
        # ── debug: log all non-text message types ──
        if msg and not msg.get("text") and not msg.get("contact") and not msg.get("successful_payment") and not msg.get("photo") and not msg.get("document"):
            import logging as _log
            _log.getLogger(__name__).warning(f"BALE unknown message type, keys: {list(msg.keys())}, payload_keys: {list(payload.keys())}")
        # ── callback_query ──
        cbq = payload.get("callback_query")
        if cbq:
            from_user = cbq.get("from") or {}
            cbq_msg = cbq.get("message") or {}
            chat = cbq_msg.get("chat") or {}
            return {
                "external_message_id": str(cbq.get("id", "")),
                "chat_id": str(chat.get("id", "")),
                "user_id": str(from_user.get("id", "") or from_user.get("user_id", "")),
                "text": cbq.get("data", ""),
                "entities": {
                    "is_callback": True,
                    "callback_query_id": cbq.get("id"),
                    "message_id": cbq_msg.get("message_id"),
                    "from": from_user,
                },
            }
        # ── plain message ──
        user = payload.get("user") or msg.get("from") or {}
        chat = msg.get("chat") or {}
        return {
            "external_message_id": str(msg.get("message_id", "")),
            "chat_id": str(chat.get("id", "") or msg.get("chat_id", "")),
            "user_id": str(user.get("user_id", "") or user.get("id", "")),
            "text": msg.get("text", ""),
            "entities": {"from": user},
        }

    if platform_name == "EITAA":
        msg = payload.get("message") or {}
        return {
            "external_message_id": str(payload.get("update_id", "")),
            "chat_id": str(msg.get("chat_id", "")),
            "user_id": str(msg.get("from_id", "")),
            "text": msg.get("text", ""),
            "entities": msg,
        }
    if platform_name == "RUBIKA":
        body = payload.get("body") or {}
        ctx = payload.get("context") or {}
        return {
            "external_message_id": str(ctx.get("message_id", "")),
            "chat_id": str(body.get("chat_id", "")),
            "user_id": str(body.get("sender_user_id", "")),
            "text": body.get("text", ""),
            "entities": body,
        }
    return {"external_message_id": "", "chat_id": "", "user_id": "", "text": "", "entities": {}}


def _process_webhook(platform_name, payload):
    try:
        payload_hash = hashlib.sha256(
            json.dumps(payload, sort_keys=True, default=str).encode()
        ).hexdigest()

        WebhookLog.objects.create(
            platform=platform_name,
            payload_hash=payload_hash,
            status="RECEIVED",
        )

        platform = Platform.objects.filter(name=platform_name, is_active=True).first()
        if not platform:
            logger.warning(f"Platform {platform_name} is not active")
            return {"status": "ok"}

        normalized = _normalize(platform_name, payload)

        msg = UnifiedMessage.objects.create(
            platform=platform,
            external_message_id=normalized["external_message_id"],
            chat_id=normalized["chat_id"],
            user_id=normalized["user_id"],
            text=normalized["text"],
            entities=normalized["entities"],
            processed=False,
        )

        WebhookLog.objects.filter(payload_hash=payload_hash).update(
            status="COMPLETED", processed_at=timezone.now(),
        )

        process_unified_message.delay(str(msg.id))
        return {"status": "ok"}
    except Exception as e:
        logger.error(f"Webhook processing error for {platform_name}: {e}")
        return {"error": str(e)}


class TelegramWebhookView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        return Response(_process_webhook("TELEGRAM", request.data))


class BaleWebhookView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        return Response(_process_webhook("BALE", request.data))


class EitaaWebhookView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        return Response(_process_webhook("EITAA", request.data))


class RubikaWebhookView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        return Response(_process_webhook("RUBIKA", request.data))


class PluginHeartbeatView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        return Response({"status": "ok"})


class PluginSyncView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        return Response({"synced": True})


class PluginLicenseCheckView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        return Response({"valid": True, "plan": "FREE"})


class KnowledgeBaseSyncView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        """Receive knowledge base entries from WordPress plugin."""
        from apps.bot_engine.models import KnowledgeBase
        entries = request.data.get("entries", [])
        merchant_domain = request.data.get("merchant_domain", "")
        synced = 0
        for entry in entries:
            kb_id = entry.get("id")
            if kb_id:
                KnowledgeBase.objects.update_or_create(
                    external_id=str(kb_id),
                    merchant_domain=merchant_domain,
                    defaults={
                        "title": entry.get("title", ""),
                        "content": entry.get("content", ""),
                        "keywords": entry.get("keywords", ""),
                        "is_active": entry.get("is_active", True),
                    },
                )
                synced += 1
        return Response({"synced": synced})


class KnowledgeBaseOCRView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        """Receive uploaded file, extract text via OCR/PDF parsing, return extracted content."""
        from apps.bot_engine.ocr import extract_text_from_file

        uploaded_file = request.FILES.get("file")
        if not uploaded_file:
            return Response({"error": "No file provided"}, status=400)

        filename = uploaded_file.name
        file_content = uploaded_file.read()
        mime_type = uploaded_file.content_type

        text = extract_text_from_file(file_content, filename, mime_type)

        if not text:
            return Response({
                "error": f"Could not extract text from {filename}. The file may be image-only with no readable text, or the format is not supported.",
                "text": "",
                "filename": filename,
            }, status=200)

        return Response({
            "text": text,
            "filename": filename,
            "char_count": len(text),
        })


class BroadcastView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        platforms = request.data.get("platforms", [])
        message = request.data.get("message", "")
        count = 0
        for platform_name in platforms:
            try:
                platform = Platform.objects.get(name=platform_name.upper())
            except Platform.DoesNotExist:
                continue
            UnifiedMessage.objects.create(
                platform=platform,
                chat_id="broadcast",
                user_id="admin",
                text=message,
                processed=True,
            )
            count += 1
        return Response({"broadcast_sent": count})
