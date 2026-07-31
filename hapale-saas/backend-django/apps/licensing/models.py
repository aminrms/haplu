from django.db import models
from uuid import uuid4


class LicenseKey(models.Model):
    PLAN_CHOICES = [
        ("FREE", "Free"),
        ("PRO", "Pro"),
        ("VIP", "VIP"),
    ]
    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("EXPIRED", "Expired"),
        ("REVOKED", "Revoked"),
        ("PENDING", "Pending"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    key = models.CharField(max_length=32, unique=True, editable=False)
    user = models.ForeignKey(
        "authentication.User",
        on_delete=models.CASCADE,
        related_name="licenses",
    )
    plan = models.CharField(max_length=10, choices=PLAN_CHOICES, default="FREE")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    max_seats = models.PositiveIntegerField(default=1)
    active_seats = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.key[:8]}... ({self.plan})"


class DomainSeat(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    license = models.ForeignKey(
        LicenseKey, on_delete=models.CASCADE, related_name="domain_seats"
    )
    domain = models.CharField(max_length=500)
    fingerprint = models.CharField(max_length=128)
    bound_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("license", "domain", "fingerprint")

    def __str__(self):
        return f"{self.domain} ({self.license.key[:8]}...)"
