from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.utils import timezone
from datetime import timedelta

from apps.commerce.models import Subscription, Coupon, OrderSync
from apps.commerce.serializers import (
    SubscriptionSerializer,
    SubscriptionCreateSerializer,
    CouponListSerializer,
    CouponRedeemSerializer,
    OrderSyncSerializer,
)


class SubscriptionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        subs = Subscription.objects.filter(user=request.user).order_by("-created_at")
        serializer = SubscriptionSerializer(subs, many=True)
        return Response(serializer.data)


class SubscriptionCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SubscriptionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = serializer.validated_data["plan"]
        amount = serializer.validated_data["amount"]
        currency = serializer.validated_data["currency"]
        interval = serializer.validated_data["interval"]

        subscription = Subscription.objects.create(
            user=request.user,
            plan=plan,
            amount=amount,
            currency=currency,
            interval=interval,
            current_period_start=timezone.now(),
            current_period_end=timezone.now() + timedelta(days=30 if interval == "MONTHLY" else 365),
            status="TRIALING",
        )
        return Response(SubscriptionSerializer(subscription).data, status=status.HTTP_201_CREATED)


class CouponListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        coupons = Coupon.objects.filter(is_active=True)
        serializer = CouponListSerializer(coupons, many=True)
        return Response(serializer.data)


class CouponRedeemView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from apps.commerce.serializers import CouponRedeemSerializer
        serializer = CouponRedeemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        coupon = serializer.validated_data["code"]
        coupon.used_count += 1
        coupon.save()
        return Response({
            "code": coupon.code,
            "discount_percent": str(coupon.discount_percent),
            "message": "Coupon applied successfully.",
        })