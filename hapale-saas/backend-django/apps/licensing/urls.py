from django.urls import path
from apps.licensing.views import (
    LicenseListCreateView,
    LicenseDetailView,
    LicenseValidateView,
    DomainSeatListView,
)

urlpatterns = [
    path("keys/", LicenseListCreateView.as_view(), name="license-list"),
    path("keys/<str:key>/", LicenseDetailView.as_view(), name="license-detail"),
    path("keys/<str:key>/validate/", LicenseValidateView.as_view(), name="license-validate"),
    path("keys/<str:key>/domains/", DomainSeatListView.as_view(), name="license-domains"),
]