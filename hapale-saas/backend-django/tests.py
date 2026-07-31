import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.authentication.serializers import RegisterSerializer, LoginSerializer
from apps.licensing.serializers import LicenseKeySerializer, LicenseKeyCreateSerializer
from apps.commerce.serializers import SubscriptionSerializer, CouponRedeemSerializer
from apps.bot_engine.serializers import TelegramWebhookSerializer

User = get_user_model()


class RegisterSerializerTest(TestCase):
    def test_valid_registration(self):
        data = {
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpass123!",
            "password_confirm": "testpass123!",
            "full_name": "Test User",
        }
        serializer = RegisterSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_password_mismatch(self):
        data = {
            "email": "test2@example.com",
            "username": "testuser2",
            "password": "testpass123!",
            "password_confirm": "wrongpass",
        }
        serializer = RegisterSerializer(data=data)
        self.assertFalse(serializer.is_valid())


class LicenseKeySerializerTest(TestCase):
    def test_license_key_serialization(self):
        user = User.objects.create_user(username="licuser", email="lic@test.com", password="pass123")
        from apps.licensing.models import LicenseKey
        key = LicenseKey.objects.create(
            key="ABC123DEF456",
            user=user,
            plan="PRO",
            status="ACTIVE",
        )
        serializer = LicenseKeySerializer(key)
        self.assertEqual(serializer.data["plan"], "PRO")
        self.assertEqual(serializer.data["status"], "ACTIVE")


class TelegramWebhookSerializerTest(TestCase):
    def test_valid_telegram_payload(self):
        data = {
            "update_id": 123456789,
            "message": {
                "message_id": 1,
                "chat": {"id": 987654321},
                "from": {"id": 12345},
                "text": "Hello bot",
            },
        }
        serializer = TelegramWebhookSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)


def run_all_tests():
    import unittest
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=".", pattern="tests.py")
    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)


if __name__ == "__main__":
    run_all_tests()
