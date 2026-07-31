from django.urls import path
from apps.commerce.views import (
    SubscriptionListView,
    SubscriptionCreateView,
    CouponListView,
    CouponRedeemView,
)

urlpatterns = [
    path("subscriptions/", SubscriptionListView.as_view(), name="subscription-list"),
    path("subscriptions/new/", SubscriptionCreateView.as_view(), name="subscription-create"),
    path("coupons/", CouponListView.as_view(), name="coupon-list"),
    path("coupons/redeem/", CouponRedeemView.as_view(), name="coupon-redeem"),
]