"""Message routing logic for dispatching bot messages to AI or Commerce handlers."""
import re

# Persian/Arabic numeral → ASCII mapping
_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

_PHONE_RE = re.compile(r"09\d{9}")
_ORDER_RE = re.compile(r"#?(\d{4,})")


def normalize_persian_digits(text: str) -> str:
    """Convert Persian/Arabic numerals to ASCII digits."""
    return text.translate(_PERSIAN_DIGITS)


def route_message(text):
    text = normalize_persian_digits(text.strip())
    text_lower = text.lower()

    # Phone numbers go to commerce
    if _PHONE_RE.search(text):
        return "commerce"

    # Order references go to commerce
    if _ORDER_RE.search(text):
        return "commerce"

    # Persian and English commerce keywords — use simple `in` for Persian (no \b)
    persian_keywords = ["سفارش", "پیگیری", "ارسال", "محصول", "قیمت", "خرید", "پرداخت", "فاکتور"]
    english_keywords = ["order", "track", "shipping", "delivered", "status", "product", "price", "catalog", "search", "buy", "pay", "invoice"]

    for kw in persian_keywords:
        if kw in text:
            return "commerce"
    for kw in english_keywords:
        if kw in text_lower:
            return "commerce"

    return "ai"


def extract_order_reference(text):
    text = normalize_persian_digits(text)
    match = _ORDER_RE.search(text)
    return match.group(0) if match else None
