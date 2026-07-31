"""Management command to register webhooks with all bot platforms."""
from django.core.management.base import BaseCommand
from apps.bot_engine.models import Platform


class Command(BaseCommand):
    help = "Register webhook URLs with all active bot platforms."

    def add_arguments(self, parser):
        parser.add_argument(
            "--base-url",
            type=str,
            default="https://hapale.ir",
            help="Base URL of the hapale.ir server",
        )

    def handle(self, *args, **options):
        base_url = options["base_url"].rstrip("/")
        for platform in Platform.objects.filter(is_active=True):
            webhook_url = f"{base_url}/api/v1/bots/webhook/{platform.name.lower()}/"
            self.stdout.write(
                self.style.SUCCESS(
                    f"Setting webhook for {platform.name}: {webhook_url}"
                )
            )
            self.stdout.write(
                self.style.NOTICE(
                    f"  -> Set this URL on the {platform.name} BotFather / Developer Panel"
                )
            )

        self.stdout.write(self.style.SUCCESS("Webhook setup instructions printed."))
