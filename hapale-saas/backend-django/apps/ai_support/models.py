from django.db import models
from uuid import uuid4



class Conversation(models.Model):
    PLATFORM_CHOICES = [
        ("TELEGRAM", "Telegram"),
        ("BALE", "Bale"),
        ("EITAA", "Eitaa"),
        ("RUBIKA", "Rubika"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    user = models.ForeignKey(
        "authentication.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="conversations",
    )
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    bot_chat_id = models.CharField(max_length=255)
    merchant_domain = models.CharField(max_length=500)
    opened_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.platform} chat {self.bot_chat_id[:16]}..."


class ChatMessage(models.Model):
    ROLE_CHOICES = [
        ("CUSTOMER", "Customer"),
        ("ASSISTANT", "Assistant"),
        ("SYSTEM", "System"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    entities = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.role}: {self.content[:60]}..."


class NotificationTemplate(models.Model):
    TEMPLATE_TYPES = [
        ("ORDER_UPDATE", "Order Update"),
        ("ORDER_CONFIRM", "Order Confirmation"),
        ("ORDER_SHIP", "Order Shipped"),
        ("PROMOTION", "Promotion"),
        ("SURVEY", "Survey"),
        ("WELCOME", "Welcome"),
    ]
    name = models.CharField(max_length=100, unique=True)
    template_type = models.CharField(max_length=30, choices=TEMPLATE_TYPES)
    subject_template = models.CharField(max_length=500)
    body_template = models.TextField()
    platforms = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class NotificationDispatch(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    template = models.ForeignKey(NotificationTemplate, on_delete=models.CASCADE, related_name="dispatches")
    recipient = models.CharField(max_length=255)
    merchant_domain = models.CharField(max_length=500)
    subject = models.TextField()
    body = models.TextField()
    platforms_sent = models.JSONField(default=list)
    status = models.CharField(max_length=20, choices=[("PENDING", "Pending"), ("SENT", "Sent"), ("FAILED", "Failed")], default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Notification {self.id} to {self.recipient}"



