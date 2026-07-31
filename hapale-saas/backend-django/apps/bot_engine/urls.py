from django.urls import path
from apps.bot_engine.views import (
    TelegramWebhookView,
    BaleWebhookView,
    EitaaWebhookView,
    RubikaWebhookView,
    PluginHeartbeatView,
    PluginSyncView,
    PluginLicenseCheckView,
    KnowledgeBaseSyncView,
    KnowledgeBaseOCRView,
    BroadcastView,
)

urlpatterns = [
    path("webhook/telegram/", TelegramWebhookView.as_view(), name="telegram-webhook"),
    path("webhook/bale/", BaleWebhookView.as_view(), name="bale-webhook"),
    path("webhook/eitaa/", EitaaWebhookView.as_view(), name="eitaa-webhook"),
    path("webhook/rubika/", RubikaWebhookView.as_view(), name="rubika-webhook"),
    path("kb/sync/", KnowledgeBaseSyncView.as_view(), name="kb-sync"),
    path("kb/ocr/", KnowledgeBaseOCRView.as_view(), name="kb-ocr"),
    path("conversations/", PluginHeartbeatView.as_view(), name="list-conversations"),
    path("broadcast/", BroadcastView.as_view(), name="broadcast"),
]