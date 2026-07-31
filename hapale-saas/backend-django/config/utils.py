import hashlib
import secrets
import string
from datetime import datetime, timedelta


def generate_license_key() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(32))


def fingerprint_from_domain(domain: str) -> str:
    return hashlib.sha256(domain.encode()).hexdigest()[:32]


def generate_slug(text: str, max_length: int = 50) -> str:
    slug = text.lower().replace(" ", "-")
    return slug[:max_length].strip("-")


def utc_now() -> datetime:
    return datetime.utcnow()


def expires_from_now(days: int = 365) -> datetime:
    return utc_now() + timedelta(days=days)
