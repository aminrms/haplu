from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.utils import timezone
from datetime import timedelta, datetime
import uuid

from apps.licensing.models import LicenseKey, DomainSeat
from apps.licensing.serializers import (
    LicenseKeySerializer,
    LicenseKeyCreateSerializer,
    DomainSeatSerializer,
    DomainSeatBindSerializer,
    LicenseDetailSerializer,
)


class LicenseListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        keys = LicenseKey.objects.filter(user=request.user).order_by("-created_at")
        serializer = LicenseKeySerializer(keys, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = LicenseKeyCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        key_value = str(uuid.uuid4()).replace("-", "")[:32].upper()
        plan = serializer.validated_data["plan"]
        max_seats = serializer.validated_data.get("max_seats", 1)

        expires = timezone.now() + timedelta(days=365)
        license_key = LicenseKey.objects.create(
            key=key_value,
            user=request.user,
            plan=plan,
            status="ACTIVE",
            expires_at=expires,
            max_seats=max_seats,
            active_seats=0,
        )
        return Response(LicenseKeySerializer(license_key).data, status=status.HTTP_201_CREATED)


class LicenseDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, key):
        try:
            license_key = LicenseKey.objects.get(key=key, user=request.user)
        except LicenseKey.DoesNotExist:
            return Response({"error": "license key not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = LicenseDetailSerializer(license_key)
        return Response(serializer.data)

    def patch(self, request, key):
        try:
            license_key = LicenseKey.objects.get(key=key, user=request.user)
        except LicenseKey.DoesNotExist:
            return Response({"error": "license key not found"}, status=status.HTTP_404_NOT_FOUND)

        if license_key.status == "REVOKED":
            return Response({"error": "revoked license"}, status=status.HTTP_400_BAD_REQUEST)

        new_status = request.data.get("status")
        if new_status:
            license_key.status = new_status
            if new_status == "REVOKED":
                license_key.revoked_at = timezone.now()
                license_key.active_seats = 0
        license_key.save()
        return Response(LicenseKeySerializer(license_key).data)

    def delete(self, request, key):
        try:
            license_key = LicenseKey.objects.get(key=key, user=request.user)
        except LicenseKey.DoesNotExist:
            return Response({"error": "license key not found"}, status=status.HTTP_404_NOT_FOUND)
        license_key.status = "REVOKED"
        license_key.revoked_at = timezone.now()
        license_key.active_seats = 0
        license_key.save()
        return Response({"status": "revoked"}, status=status.HTTP_200_OK)


class LicenseValidateView(APIView):
    permission_classes = []

    def post(self, request, key):
        from apps.licensing.serializers import DomainSeatBindSerializer
        serializer = DomainSeatBindSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        domain = serializer.validated_data["domain"]
        fingerprint = serializer.validated_data["fingerprint"]

        try:
            license_key = LicenseKey.objects.get(key=key)
        except LicenseKey.DoesNotExist:
            return Response({"valid": False}, status=status.HTTP_404_NOT_FOUND)

        if license_key.status != "ACTIVE":
            return Response(
                {"valid": False, "reason": "license not active"},
                status=status.HTTP_200_OK,
            )

        if license_key.expires_at and license_key.expires_at < timezone.now():
            return Response(
                {"valid": False, "reason": "license expired"},
                status=status.HTTP_200_OK,
            )

        DomainSeat.objects.update_or_create(
            license=license_key,
            domain=domain,
            fingerprint=fingerprint,
            defaults={"last_seen_at": timezone.now(), "is_active": True},
        )

        return Response(
            {
                "valid": True,
                "plan": license_key.plan,
                "expires_at": license_key.expires_at.isoformat() if license_key.expires_at else None,
                "max_seats": license_key.max_seats,
                "active_seats": license_key.active_seats,
            },
        )


class DomainSeatListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, key):
        try:
            license_key = LicenseKey.objects.get(key=key, user=request.user)
        except LicenseKey.DoesNotExist:
            return Response({"error": "license key not found"}, status=status.HTTP_404_NOT_FOUND)

        seats = DomainSeat.objects.filter(license=license_key)
        serializer = DomainSeatSerializer(seats, many=True)
        return Response(serializer.data)