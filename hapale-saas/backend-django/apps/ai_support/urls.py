from django.urls import path
from apps.ai_support.views import AIChatView, ConversationDetailView, NotificationSendView, NotificationListView

urlpatterns = [
    path("chat/", AIChatView.as_view(), name="ai-chat"),
    path("conversations/<uuid:pk>/", ConversationDetailView.as_view(), name="conversation-detail"),
    path("notifications/send/", NotificationSendView.as_view(), name="notification-send"),
    path("notifications/", NotificationListView.as_view(), name="notification-list"),
]
