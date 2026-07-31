from rest_framework import serializers
from apps.bot_engine.models import Platform, UnifiedMessage, WebhookLog


class PlatformSerializer(serializers.ModelSerializer):
    class Meta:
        model = Platform
        fields = ["id", "name", "bot_username", "is_active", "webhook_url", "created_at"]
        read_only_fields = "__all__"


class TelegramWebhookSerializer(serializers.Serializer):
    update_id = serializers.IntegerField()
    message = serializers.DictField(required=False, default={})
    edited_message = serializers.DictField(required=False, default={})
    callback_query = serializers.DictField(required=False, default={})


class BaleWebhookSerializer(serializers.Serializer):
    event = serializers.CharField()
    message = serializers.DictField(required=False, default={})
    user = serializers.DictField(required=False, default={})


class EitaaWebhookSerializer(serializers.Serializer):
    update_id = serializers.CharField()
    message = serializers.DictField(required=False, default={})


class RubikaWebhookSerializer(serializers.Serializer):
    body = serializers.DictField(required=False, default={})
    context = serializers.DictField(required=False, default={})