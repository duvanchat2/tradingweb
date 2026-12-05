"""Encryption for sensitive application fields stored in PostgreSQL."""
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


def _cipher(secret: str) -> Fernet:
    key = hashlib.sha256(secret.encode('utf-8')).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def encrypt_field(value: str) -> str:
    settings = get_settings()
    if settings.field_encryption_key:
        return 'v2:' + _cipher(settings.field_encryption_key).encrypt(value.encode('utf-8')).decode('ascii')
    return _cipher(settings.jwt_secret).encrypt(value.encode('utf-8')).decode('ascii')


def decrypt_field(value: str | None) -> str | None:
    if not value:
        return None
    try:
        settings = get_settings()
        if value.startswith('v2:'):
            if not settings.field_encryption_key:
                return None
            return _cipher(settings.field_encryption_key).decrypt(value[3:].encode('ascii')).decode('utf-8')
        return _cipher(settings.jwt_secret).decrypt(value.encode('ascii')).decode('utf-8')
    except InvalidToken:
        return None
