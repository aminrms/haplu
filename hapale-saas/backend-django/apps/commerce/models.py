from django.db import models
from uuid import uuid4


class Subscription(models.Model):
    PLAN_CHOICES = [
        ("FREE", "Free"),
        ("PRO", "Pro"),
        ("VIP", "VIP"),
    ]
    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("CANCELED", "Canceled"),
        ("PAST_DUE", "Past Due"),
        ("TRIALING", "Trialing"),
    ]
    INTERVAL_CHOICES = [
        ("MONTHLY", "Monthly"),
        ("YEARLY", "Yearly"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    user = models.ForeignKey(
        "authentication.User",
        on_delete=models.CASCADE,
        related_name="subscriptions",
    )
    plan = models.CharField(max_length=10, choices=PLAN_CHOICES, default="FREE")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    interval = models.CharField(max_length=10, choices=INTERVAL_CHOICES, default="MONTHLY")
    started_at = models.DateTimeField(auto_now_add=True)
    current_period_start = models.DateTimeField()
    current_period_end = models.DateTimeField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="TRIALING")
    stripe_subscription_id = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.user.email} - {self.plan}"


class Coupon(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    code = models.CharField(max_length=50, unique=True)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2)
    max_uses = models.PositiveIntegerField(default=1)
    used_count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.code


class OrderSync(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    merchant_domain = models.CharField(max_length=500)
    woocommerce_order_id = models.BigIntegerField()
    local_order_ref = models.CharField(max_length=100, unique=True)
    status = models.JSONField(default=dict)
    synced_at = models.DateTimeField(auto_now=True)
    last_synced_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("merchant_domain", "woocommerce_order_id")

    def __str__(self):
        return f"Order {self.woocommerce_order_id} @ {self.merchant_domain}"
