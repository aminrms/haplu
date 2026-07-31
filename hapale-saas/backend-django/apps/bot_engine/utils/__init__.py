"""Bot engine utility helpers for signature verification, message parsing, and outbound messaging."""
import hashlib
import hmac
import json
import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org/bot{token}"
BALE_API_BASE = "https://tapi.bale.ai/bot{token}"


def _get_telegram_proxies():
    proxy_url = getattr(settings, "TELEGRAM_PROXY", None)
    if proxy_url:
        return {"http": proxy_url, "https": proxy_url}
    return None


def verify_telegram_signature(payload: dict, secret: str) -> bool:
    received = payload.get("headers", {}).get("x-telegram-bot-api-secret-token", "")
    expected = hmac.new(
        secret.encode(),
        b"",
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(received, expected)


def verify_token(secret_header: str, expected_secret: str) -> bool:
    return hmac.compare_digest(secret_header or "", expected_secret or "")


def send_telegram_message(token: str, chat_id: str, text: str, reply_markup: dict = None) -> bool:
    url = f"{TELEGRAM_API_BASE.format(token=token)}/sendMessage"
    payload = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        resp = requests.post(url, json=payload, timeout=10, proxies=_get_telegram_proxies())
        resp.raise_for_status()
        logger.info(f"Telegram message sent to {chat_id}: {resp.status_code}")
        return True
    except Exception as e:
        logger.error(f"Failed to send Telegram message to {chat_id}: {e}")
        return False


def send_bale_message(token: str, chat_id: str, text: str, reply_markup: dict = None) -> bool:
    url = f"{BALE_API_BASE.format(token=token)}/sendMessage"
    payload = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        resp = requests.post(url, json=payload, timeout=30)
        resp.raise_for_status()
        logger.info(f"Bale message sent to {chat_id}: {resp.status_code}")
        return True
    except Exception as e:
        logger.error(f"Failed to send Bale message to {chat_id}: {e}")
        return False


def answer_bale_callback(token: str, callback_query_id: str, text: str = "") -> bool:
    url = f"{BALE_API_BASE.format(token=token)}/answerCallbackQuery"
    payload = {"callback_query_id": callback_query_id}
    if text:
        payload["text"] = text
    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"Failed to answer Bale callback: {e}")
        return False


def answer_telegram_callback(token: str, callback_query_id: str, text: str = "") -> bool:
    url = f"{TELEGRAM_API_BASE.format(token=token)}/answerCallbackQuery"
    payload = {"callback_query_id": callback_query_id}
    if text:
        payload["text"] = text
    try:
        resp = requests.post(url, json=payload, timeout=10, proxies=_get_telegram_proxies())
        resp.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"Failed to answer Telegram callback: {e}")
        return False


def build_inline_keyboard(rows: list) -> dict:
    return {"inline_keyboard": rows}


def build_contact_keyboard() -> dict:
    """Build a ReplyKeyboardMarkup with a 'Share Phone Number' button."""
    return {
        "keyboard": [[{"text": "\U0001f4de اشتراک‌گذاری شماره تلفن", "request_contact": True}]],
        "resize_keyboard": True,
        "one_time_keyboard": True,
    }


def build_reply_keyboard(rows: list[list[str]], resize: bool = True) -> dict:
    """Build a persistent ReplyKeyboardMarkup (bottom bar keyboard).

    Args:
        rows: List of rows, each row is a list of button text strings.
        resize: Whether to resize the keyboard (default True).
    """
    keyboard = []
    for row in rows:
        keyboard.append([{"text": text} for text in row])
    result = {"keyboard": keyboard, "resize_keyboard": resize}
    return result


def build_remove_keyboard() -> dict:
    """Build a ReplyKeyboardMarkup that hides the keyboard."""
    return {"remove_keyboard": True}


# ---------------------------------------------------------------------------
# Edit message helpers (for in-place navigation without sending new messages)
# ---------------------------------------------------------------------------

def edit_telegram_message(token: str, chat_id: str, message_id: int, text: str, reply_markup: dict = None) -> bool:
    url = f"{TELEGRAM_API_BASE.format(token=token)}/editMessageText"
    payload = {"chat_id": chat_id, "message_id": message_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        resp = requests.post(url, json=payload, timeout=10, proxies=_get_telegram_proxies())
        resp.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"Failed to edit Telegram message {message_id}: {e}")
        return False


def edit_bale_message(token: str, chat_id: str, message_id: int, text: str, reply_markup: dict = None) -> bool:
    url = f"{BALE_API_BASE.format(token=token)}/editMessageText"
    payload = {"chat_id": chat_id, "message_id": message_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        resp = requests.post(url, json=payload, timeout=30)
        resp.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"Failed to edit Bale message {message_id}: {e}")
        return False


def edit_platform_message(platform_name: str, token: str, chat_id: str, message_id: int, text: str, reply_markup: dict = None) -> bool:
    """Edit an existing message in-place instead of sending a new one."""
    if not message_id:
        return False
    if platform_name == "TELEGRAM":
        return edit_telegram_message(token, chat_id, message_id, text, reply_markup)
    elif platform_name == "BALE":
        return edit_bale_message(token, chat_id, message_id, text, reply_markup)
    return False


def send_platform_message(platform_name: str, token: str, chat_id: str, text: str, reply_markup: dict = None) -> bool:
    if platform_name == "TELEGRAM":
        return send_telegram_message(token, chat_id, text, reply_markup)
    elif platform_name == "BALE":
        return send_bale_message(token, chat_id, text, reply_markup)
    else:
        logger.warning(f"Outbound messaging not supported for platform: {platform_name}")
        return False


def answer_platform_callback(platform_name: str, token: str, callback_query_id: str, text: str = "") -> bool:
    if platform_name == "TELEGRAM":
        return answer_telegram_callback(token, callback_query_id, text)
    elif platform_name == "BALE":
        return answer_bale_callback(token, callback_query_id, text)
    return False


# ---------------------------------------------------------------------------
# Invoice / Payment helpers
# ---------------------------------------------------------------------------

def send_bale_invoice(
    token: str,
    chat_id: str,
    title: str,
    description: str,
    payload: str,
    provider_token: str,
    prices: list[dict],
    photo_url: str = "",
) -> dict | None:
    """Send a payment request (sendInvoice) via Bale wallet API.

    Args:
        token: Bot token for authentication.
        chat_id: Target chat (user) ID.
        title: Product name (1-32 chars).
        description: Product description (1-255 chars).
        payload: Internal payload string (1-128 bytes).
        provider_token: Wallet provider token from @botfather.
        prices: List of {"label": str, "amount": int} (amount in IRR).
        photo_url: Optional product image URL.

    Returns:
        Response JSON dict on success, None on failure.
    """
    url = f"{BALE_API_BASE.format(token=token)}/sendInvoice"
    body = {
        "chat_id": chat_id,
        "title": title[:32],
        "description": description[:255],
        "payload": payload[:128],
        "provider_token": provider_token,
        "prices": prices,
    }
    if photo_url:
        body["photo_url"] = photo_url
    try:
        resp = requests.post(url, json=body, timeout=30)
        data = resp.json()
        logger.info(f"Bale invoice response for chat {chat_id}: {data}")
        if data.get("ok"):
            logger.info(f"Bale invoice sent to {chat_id}: {data['result'].get('message_id')}")
            return data
        logger.error(f"Bale invoice error for chat {chat_id}: {data}")
        return None
    except Exception as e:
        logger.error(f"Failed to send Bale invoice to {chat_id}: {e}")
        return None


def send_telegram_invoice(
    token: str,
    chat_id: str,
    title: str,
    description: str,
    payload: str,
    provider_token: str,
    prices: list[dict],
    currency: str = "IRR",
    photo_url: str = "",
) -> dict | None:
    """Send a payment request (sendInvoice) via Telegram API."""
    url = f"{TELEGRAM_API_BASE.format(token=token)}/sendInvoice"
    body = {
        "chat_id": chat_id,
        "title": title[:32],
        "description": description[:255],
        "payload": payload[:128],
        "provider_token": provider_token,
        "currency": currency,
        "prices": prices,
    }
    if photo_url:
        body["photo_url"] = photo_url
    try:
        resp = requests.post(url, json=body, timeout=15, proxies=_get_telegram_proxies())
        data = resp.json()
        logger.info(f"Telegram invoice response for chat {chat_id}: {data}")
        if data.get("ok"):
            logger.info(f"Telegram invoice sent to {chat_id}: {data['result'].get('message_id')}")
            return data
        logger.error(f"Telegram invoice error for chat {chat_id}: {data}")
        return None
    except Exception as e:
        logger.error(f"Failed to send Telegram invoice to {chat_id}: {e}")
        return None


def answer_pre_checkout(platform_name: str, token: str, pre_checkout_query_id: str, ok: bool = True, error_message: str = "") -> bool:
    """Answer a pre_checkout_query to confirm or reject a pending payment."""
    if platform_name == "BALE":
        base = BALE_API_BASE.format(token=token)
    elif platform_name == "TELEGRAM":
        base = TELEGRAM_API_BASE.format(token=token)
    else:
        return False

    url = f"{base}/answerPreCheckoutQuery"
    body = {"pre_checkout_query_id": pre_checkout_query_id, "ok": ok}
    if not ok and error_message:
        body["error_message"] = error_message
    try:
        proxies = _get_telegram_proxies() if platform_name == "TELEGRAM" else None
        resp = requests.post(url, json=body, timeout=10, proxies=proxies)
        resp.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"Failed to answer pre_checkout on {platform_name}: {e}")
        return False


# ---------------------------------------------------------------------------
# File download helpers (for receipt OCR)
# ---------------------------------------------------------------------------

def get_bot_file_url(platform_name: str, token: str, file_id: str) -> str | None:
    """Resolve a file_id to a downloadable URL via getFile API."""
    if platform_name == "TELEGRAM":
        base = TELEGRAM_API_BASE.format(token=token)
        proxies = _get_telegram_proxies()
    elif platform_name == "BALE":
        base = BALE_API_BASE.format(token=token)
        proxies = None
    else:
        return None

    url = f"{base}/getFile"
    try:
        resp = requests.post(url, json={"file_id": file_id}, timeout=15, proxies=proxies)
        resp.raise_for_status()
        data = resp.json()
        if data.get("ok"):
            file_path = data["result"].get("file_path", "")
            return f"{base}/file/{file_path}"
    except Exception as e:
        logger.error(f"Failed to get file URL for {file_id}: {e}")
    return None


def download_bot_file(platform_name: str, token: str, file_id: str) -> bytes | None:
    """Download a file by file_id, returning raw bytes or None."""
    file_url = get_bot_file_url(platform_name, token, file_id)
    if not file_url:
        return None
    try:
        proxies = _get_telegram_proxies() if platform_name == "TELEGRAM" else None
        resp = requests.get(file_url, timeout=30, proxies=proxies)
        resp.raise_for_status()
        return resp.content
    except Exception as e:
        logger.error(f"Failed to download file {file_id}: {e}")
        return None
