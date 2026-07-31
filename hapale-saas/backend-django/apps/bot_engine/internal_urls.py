from django.urls import path
from apps.bot_engine.views import (
    PluginHeartbeatView,
    PluginSyncView,
    PluginLicenseCheckView,
    BroadcastView,
)

urlpatterns = [
    path("heartbeat/", PluginHeartbeatView.as_view(), name="plugin-heartbeat"),
    path("sync/", PluginSyncView.as_view(), name="plugin-sync"),
    path("license-check/", PluginLicenseCheckView.as_view(), name="plugin-license-check"),
    path("broadcast/", BroadcastView.as_view(), name="plugin-broadcast"),
]
