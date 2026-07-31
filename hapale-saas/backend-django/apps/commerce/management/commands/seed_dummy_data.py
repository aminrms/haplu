"""Create dummy products and unpaid orders for testing Bale/Telegram invoice payments."""
import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.authentication.models import User
from apps.commerce.models import OrderSync
from apps.bot_engine.models import Platform


DUMMY_PRODUCTS = [
    {"name": "_wireless_headphones", "name_fa": "هدفون بی‌سیم", "price": 1_250_000, "stock": 25},
    {"name": "phone_case_premium", "name_fa": "قاب گوشی پریمیوم", "price": 350_000, "stock": 100},
    {"name": "bluetooth_speaker", "name_fa": "اسپیکر بلوتوثی", "price": 2_800_000, "stock": 15},
    {"name": "power_bank_20000", "name_fa": "پاوربانک ۲۰۰۰۰ میلی‌آمپر", "price": 1_750_000, "stock": 40},
    {"name": "smart_watch_band", "name_fa": "بند ساعت هوشمند", "price": 450_000, "stock": 60},
    {"name": "usb_c_cable_2m", "name_fa": "کابل USB-C دو متری", "price": 180_000, "stock": 200},
    {"name": "laptop_stand_aluminum", "name_fa": "استند لپ‌تاپ آلومینیومی", "price": 950_000, "stock": 30},
    {"name": "webcam_1080p", "name_fa": "وب‌کم ۱۰۸۰p", "price": 1_500_000, "stock": 20},
    {"name": "mechanical_keyboard", "name_fa": "کیبورد مکانیکی", "price": 3_200_000, "stock": 12},
    {"name": "mouse_pad_xl", "name_fa": "ماوس‌پد XL", "price": 280_000, "stock": 80},
]

UNPAID_STATUSES = ["pending", "on-hold", "failed"]


DEMO_PHONE = "09936954101"


class Command(BaseCommand):
    help = "Seed dummy WooCommerce products and unpaid orders for testing invoice payments"

    def add_arguments(self, parser):
        parser.add_argument(
            "--orders", type=int, default=10,
            help="Number of unpaid orders to create (default: 10)",
        )
        parser.add_argument("--clear", action="store_true", help="Clear existing dummy data first")

    def handle(self, *args, **options):
        if options["clear"]:
            self._clear_dummy_data()

        merchant_domain = "https://hapale.ir"
        user = self._get_or_create_demo_user()

        self.stdout.write(self.style.SUCCESS(f"Creating {len(DUMMY_PRODUCTS)} dummy products..."))
        for p in DUMMY_PRODUCTS:
            self.stdout.write(
                f"  Product: {p['name_fa']} ({p['name']}) - {p['price']:,} IRR - Stock: {p['stock']}"
            )

        num_orders = options["orders"]
        self.stdout.write(self.style.WARNING(f"\nCreating {num_orders} unpaid orders..."))

        orders_created = []
        for i in range(num_orders):
            product = random.choice(DUMMY_PRODUCTS)
            qty = random.randint(1, 3)
            total = product["price"] * qty
            woocommerce_order_id = 1000 + i
            status = random.choice(UNPAID_STATUSES)
            created_at = timezone.now() - timedelta(hours=random.randint(1, 72))

            order_ref = f"WOOC-{woocommerce_order_id}-{product['name'][:8]}"

            order_sync, created = OrderSync.objects.update_or_create(
                merchant_domain=merchant_domain,
                woocommerce_order_id=woocommerce_order_id,
                defaults={
                    "local_order_ref": order_ref,
                    "status": {
                        "status": status,
                        "product": product["name"],
                        "product_fa": product["name_fa"],
                        "quantity": qty,
                        "total": str(total),
                        "currency": "IRR",
                        "customer_user_id": str(user.id),
                        "customer_email": user.email,
                        "customer_phone": DEMO_PHONE,
                        "billing_phone": DEMO_PHONE,
                        "payment_method": "bot_commerce_bale",
                        "created_at": created_at.isoformat(),
                    },
                },
            )
            orders_created.append(order_sync)
            self.stdout.write(
                f"  Order #{woocommerce_order_id}: {product['name_fa']} x{qty} = {total:,} IRR [{status}]"
            )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Done! Created {len(orders_created)} unpaid orders."))
        self.stdout.write(self.style.SUCCESS(f"Demo user: {user.email} (ID: {user.id})"))
        self.stdout.write(self.style.SUCCESS(f"Merchant domain: {merchant_domain}"))
        self.stdout.write("")
        self.stdout.write(self.style.WARNING("Use these order IDs to test sendInvoice in Bale/Telegram:"))
        for o in orders_created:
            self.stdout.write(f"  - Order #{o.woocommerce_order_id}: {o.local_order_ref} (status: {o.status.get('status')})")

    def _get_or_create_demo_user(self):
        email = "demo@hapale.ir"
        user, created = User.objects.get_or_create(
            email=email,
                defaults={
                "username": "demo_merchant",
                "full_name": "Demo Merchant",
                "company": "Hapale Demo Store",
                "role": "merchant",
                "telegram_id": 123456789,
                "bale_user_id": "987654321",
            },
        )
        if created:
            user.set_password("demo1234")
            user.save()
            self.stdout.write(self.style.SUCCESS(f"Created demo user: {email}"))
        return user

    def _clear_dummy_data(self):
        count = OrderSync.objects.filter(
            merchant_domain="https://hapale.ir",
            woocommerce_order_id__gte=1000,
        ).delete()[0]
        self.stdout.write(self.style.WARNING(f"Cleared {count} existing dummy order records."))
