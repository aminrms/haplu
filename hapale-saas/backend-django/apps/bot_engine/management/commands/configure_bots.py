"""Management command to configure bot tokens for messaging platforms."""
from django.core.management.base import BaseCommand
from apps.bot_engine.models import Platform


class Command(BaseCommand):
    help = "Configure bot tokens for Telegram, Bale, and other platforms."

    def add_arguments(self, parser):
        parser.add_argument("--telegram-token", type=str, default="", help="Telegram bot token")
        parser.add_argument("--bale-token", type=str, default="", help="Bale bot token")
        parser.add_argument("--eitaa-token", type=str, default="", help="Eitaa bot token")
        parser.add_argument("--rubika-token", type=str, default="", help="Rubika bot token")

    def handle(self, *args, **options):
        tokens = {
            "TELEGRAM": options["telegram_token"],
            "BALE": options["bale_token"],
            "EITAA": options["eitaa_token"],
            "RUBIKA": options["rubika_token"],
        }

        for platform_name, token in tokens.items():
            if not token:
                continue
            platform, created = Platform.objects.get_or_create(
                name=platform_name,
                defaults={"is_active": True},
            )
            platform.bot_token = token
            platform.is_active = True
            platform.save()
            status = "CREATED" if created else "UPDATED"
            self.stdout.write(
                self.style.SUCCESS(f"{status} {platform_name} platform with token: {token[:10]}...")
            )

        active = Platform.objects.filter(is_active=True)
        self.stdout.write(self.style.SUCCESS(f"\nActive platforms: {', '.join(p.name for p in active)}"))
