from django.db import models
from uuid import uuid4


class Platform(models.Model):
    NAME_CHOICES = [
        ("TELEGRAM", "Telegram"),
        ("BALE", "Bale"),
        ("EITAA", "Eitaa"),
        ("RUBIKA", "Rubika"),
    ]

    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=20, choices=NAME_CHOICES, unique=True)
    bot_username = models.CharField(max_length=255, blank=True)
    bot_token = models.CharField(max_length=255, blank=True)
    bot_token_hash = models.CharField(max_length=128, blank=True)
    is_active = models.BooleanField(default=True)
    webhook_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class UnifiedMessage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    platform = models.ForeignKey(Platform, on_delete=models.CASCADE, related_name="messages")
    external_message_id = models.CharField(max_length=255, blank=True)
    chat_id = models.CharField(max_length=255)
    user_id = models.CharField(max_length=255, blank=True)
    text = models.TextField()
    entities = models.JSONField(default=dict, blank=True)
    normalized_at = models.DateTimeField(auto_now_add=True)
    processed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.platform.name} msg {self.external_message_id[:16]}"


class WebhookLog(models.Model):
    STATUS_CHOICES = [
        ("RECEIVED", "Received"),
        ("PROCESSING", "Processing"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    platform = models.CharField(max_length=20)
    payload_hash = models.CharField(max_length=128)
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="RECEIVED")
    error_detail = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"{self.platform} {self.status} at {self.received_at}"


class KnowledgeBase(models.Model):
    """RAG knowledge base entries synced from WordPress for AI support responses."""
    id = models.BigAutoField(primary_key=True)
    external_id = models.CharField(max_length=100, blank=True, db_index=True)
    merchant_domain = models.CharField(max_length=255, blank=True, db_index=True)
    title = models.CharField(max_length=255)
    content = models.TextField()
    keywords = models.TextField(blank=True, help_text="Comma-separated keywords for matching")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.title
