"""Management command to poll Telegram for updates and process them."""
import time
import requests
import logging
from django.core.management.base import BaseCommand
from django.conf import settings
from apps.bot_engine.models import Platform
from apps.bot_engine.views import _process_webhook

logger = logging.getLogger(__name__)


def _get_proxies():
    proxy_url = getattr(settings, "TELEGRAM_PROXY", None)
    if proxy_url:
        return {"http": proxy_url, "https": proxy_url}
    return None


class Command(BaseCommand):
    help = "Poll Telegram API for updates using getUpdates (via proxy)"

    def add_arguments(self, parser):
        parser.add_argument("--interval", type=int, default=2, help="Polling interval in seconds")

    def handle(self, *args, **options):
        interval = options["interval"]
        try:
            platform = Platform.objects.get(name="TELEGRAM", is_active=True)
        except Platform.DoesNotExist:
            self.stderr.write(self.style.ERROR("TELEGRAM platform not configured"))
            return

        token = platform.bot_token
        base_url = f"https://api.telegram.org/bot{token}"
        proxies = _get_proxies()
        offset = 0

        self.stdout.write(self.style.SUCCESS(f"Starting Telegram polling (interval={interval}s, proxy={getattr(settings, 'TELEGRAM_PROXY', 'none')})..."))

        while True:
            try:
                resp = requests.get(
                    f"{base_url}/getUpdates",
                    params={"offset": offset, "timeout": 30},
                    timeout=35,
                    proxies=proxies,
                )
                data = resp.json()
                if not data.get("ok"):
                    logger.error(f"Telegram getUpdates error: {data}")
                    time.sleep(interval)
                    continue

                updates = data.get("result", [])
                for update in updates:
                    update_id = update.get("update_id", 0)
                    offset = update_id + 1
                    _process_webhook("TELEGRAM", update)

                if updates:
                    self.stdout.write(f"Processed {len(updates)} updates")

            except requests.exceptions.Timeout:
                pass
            except Exception as e:
                logger.error(f"Telegram polling error: {e}")
                time.sleep(interval)

            time.sleep(0.5)
