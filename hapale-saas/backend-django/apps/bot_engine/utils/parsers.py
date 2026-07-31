"""Platform-specific webhook payload parsers."""
from typing import Optional


class TelegramParser:
    @staticmethod
    def extract_text(payload: dict) -> str:
        message = payload.get("message") or payload.get("callback_query") or {}
        return message.get("text") or message.get("data") or ""

    @staticmethod
    def extract_chat_id(payload: dict) -> Optional[str]:
        message = payload.get("message") or payload.get("callback_query") or {}
        chat = message.get("chat") or {}
        return str(chat.get("id", ""))

    @staticmethod
    def extract_user_id(payload: dict) -> Optional[str]:
        update = payload.get("message") or payload.get("callback_query") or {}
        user = update.get("from") or {}
        return str(user.get("id", ""))

    @staticmethod
    def extract_entities(payload: dict) -> dict:
        message = payload.get("message") or payload.get("callback_query") or {}
        return {
            "message_id": message.get("message_id"),
            "chat_id": message.get("chat", {}).get("id"),
            "from": message.get("from"),
            "text": message.get("text") or message.get("data"),
        }


class BaleParser:
    @staticmethod
    def extract_text(payload: dict) -> str:
        message = payload.get("message") or {}
        return message.get("text", "")

    @staticmethod
    def extract_chat_id(payload: dict) -> Optional[str]:
        message = payload.get("message") or {}
        return str(message.get("chat_id", ""))

    @staticmethod
    def extract_user_id(payload: dict) -> Optional[str]:
        user = payload.get("user") or {}
        return str(user.get("user_id", ""))

    @staticmethod
    def extract_entities(payload: dict) -> dict:
        message = payload.get("message") or {}
        return {
            "message_id": message.get("message_id"),
            "chat_id": message.get("chat_id"),
            "user_id": message.get("user_id"),
            "text": message.get("text"),
        }


class EitaaParser:
    @staticmethod
    def extract_text(payload: dict) -> str:
        message = payload.get("message") or {}
        return message.get("text", "")

    @staticmethod
    def extract_chat_id(payload: dict) -> Optional[str]:
        message = payload.get("message") or {}
        return str(message.get("chat_id", ""))

    @staticmethod
    def extract_user_id(payload: dict) -> Optional[str]:
        message = payload.get("message") or {}
        return str(message.get("from_id", ""))

    @staticmethod
    def extract_entities(payload: dict) -> dict:
        message = payload.get("message") or {}
        return {
            "message_id": payload.get("update_id"),
            "chat_id": message.get("chat_id"),
            "from_id": message.get("from_id"),
            "text": message.get("text"),
        }


class RubikaParser:
    @staticmethod
    def extract_text(payload: dict) -> str:
        body = payload.get("body") or {}
        return body.get("text", "")

    @staticmethod
    def extract_chat_id(payload: dict) -> Optional[str]:
        body = payload.get("body") or {}
        return str(body.get("chat_id", ""))

    @staticmethod
    def extract_user_id(payload: dict) -> Optional[str]:
        body = payload.get("body") or {}
        return str(body.get("sender_user_id", ""))

    @staticmethod
    def extract_entities(payload: dict) -> dict:
        body = payload.get("body") or {}
        ctx = payload.get("context") or {}
        return {
            "message_id": ctx.get("message_id"),
            "chat_id": body.get("chat_id"),
            "sender_user_id": body.get("sender_user_id"),
            "text": body.get("text"),
        }


PARSERS = {
    "TELEGRAM": TelegramParser,
    "BALE": BaleParser,
    "EITAA": EitaaParser,
    "RUBIKA": RubikaParser,
}
