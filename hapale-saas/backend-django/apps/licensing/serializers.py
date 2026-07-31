from rest_framework import serializers
from apps.licensing.models import LicenseKey, DomainSeat


class LicenseKeySerializer(serializers.ModelSerializer):
    class Meta:
        model = LicenseKey
        fields = ["id", "key", "plan", "status", "max_seats", "active_seats", "expires_at"]
        read_only_fields = ["id", "key", "plan", "status", "active_seats", "expires_at"]


class LicenseKeyCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = LicenseKey
        fields = ["plan", "max_seats"]

    def validate_plan(self, value):
        if value not in ("PRO", "VIP"):
            raise serializers.ValidationError("Only PRO and VIP plans can be created via API.")
        return value


class DomainSeatSerializer(serializers.ModelSerializer):
    license_key = serializers.CharField(source="license.key", read_only=True)

    class Meta:
        model = DomainSeat
        fields = ["license_key", "domain", "fingerprint", "bound_at", "last_seen_at", "is_active"]
        read_only_fields = ["license_key", "bound_at", "last_seen_at"]


class DomainSeatBindSerializer(serializers.ModelSerializer):
    class Meta:
        model = DomainSeat
        fields = ["domain", "fingerprint"]


class LicenseDetailSerializer(serializers.ModelSerializer):
    domain_seats = DomainSeatSerializer(many=True, read_only=True)

    class Meta:
        model = LicenseKey
        fields = ["id", "key", "plan", "status", "max_seats", "active_seats", "expires_at", "domain_seats"]
        read_only_fields = "__all__"