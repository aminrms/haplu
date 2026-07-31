from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    path("api/v1/auth/", include("apps.authentication.urls")),
    path("api/v1/licensing/", include("apps.licensing.urls")),
    path("api/v1/commerce/", include("apps.commerce.urls")),
    path("api/v1/ai/", include("apps.ai_support.urls")),
    path("api/v1/bots/", include("apps.bot_engine.urls")),
    path("api/v1/internal/plugin/", include("apps.bot_engine.internal_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)