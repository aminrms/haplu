from rest_framework import serializers
from apps.ai_support.models import Conversation, ChatMessage, NotificationTemplate, NotificationDispatch


class ConversationSerializer(serializers.ModelSerializer):
    message_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = ["id", "platform", "bot_chat_id", "merchant_domain", "opened_at", "closed_at", "is_active", "message_count"]
        read_only_fields = "__all__"

    def get_message_count(self, obj):
        return obj.messages.count()


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = ["role", "content", "entities", "created_at"]
        read_only_fields = "__all__"


class NotificationTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationTemplate
        fields = ["id", "name", "template_type", "subject_template", "body_template", "platforms", "is_active"]


class NotificationDispatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationDispatch
        fields = ["id", "template", "recipient", "merchant_domain", "subject", "body", "platforms_sent", "status", "created_at", "sent_at"]
        read_only_fields = "__all__"


class AIChatRequestSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=2000)
    merchant_domain = serializers.CharField(max_length=500)
    platform = serializers.ChoiceField(choices=["TELEGRAM", "BALE", "EITAA", "RUBIKA"])
    chat_id = serializers.CharField(max_length=255)


class AIChatResponseSerializer(serializers.Serializer):
    reply = serializers.CharField()
    conversation_id = serializers.UUIDField()
    handled = serializers.BooleanField(default=False)


class NotificationSendSerializer(serializers.Serializer):
    merchant_domain = serializers.CharField(max_length=500)
    platforms = serializers.ListField(child=serializers.CharField(max_length=20))
    subject = serializers.CharField(max_length=500)
    body = serializers.CharField()
    recipient = serializers.CharField(max_length=255)