from rest_framework import serializers
from django.utils import timezone
from apps.commerce.models import Subscription, Coupon, OrderSync


class SubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = ["id", "plan", "amount", "currency", "interval", "status", "current_period_start", "current_period_end"]
        read_only_fields = ["id", "status", "current_period_start", "current_period_end"]


class SubscriptionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = ["plan", "amount", "currency", "interval"]

    def validate_plan(self, value):
        if value not in ("PRO", "VIP"):
            raise serializers.ValidationError("Subscription requires PRO or VIP plan.")
        return value


class CouponListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = ["code", "discount_percent", "used_count", "max_uses", "expires_at", "is_active"]
        read_only_fields = "__all__"


class CouponRedeemSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=50)

    def validate_code(self, value):
        from apps.commerce.models import Coupon
        coupon = Coupon.objects.filter(code=value, is_active=True).first()
        if not coupon:
            raise serializers.ValidationError("Invalid or inactive coupon.")
        if coupon.max_uses and coupon.used_count >= coupon.max_uses:
            raise serializers.ValidationError("Coupon usage limit reached.")
        if coupon.expires_at and coupon.expires_at < timezone.now():
            raise serializers.ValidationError("Coupon has expired.")
        return coupon


class OrderSyncSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderSync
        fields = ["woocommerce_order_id", "local_order_ref", "status", "synced_at"]
        read_only_fields = ["woocommerce_order_id", "local_order_ref", "synced_at"]