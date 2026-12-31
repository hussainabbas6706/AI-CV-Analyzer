"""Symmetric encryption helpers for OAuth tokens stored at rest."""

from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings


class TokenCryptoError(RuntimeError):
    """Raised when OAuth token encryption or decryption cannot be completed."""


def _fernet() -> Fernet:
    key = get_settings().oauth_encryption_key
    if not key:
        raise TokenCryptoError("OAUTH_ENCRYPTION_KEY is not configured")
    try:
        return Fernet(key.encode("utf-8"))
    except Exception as exc:
        raise TokenCryptoError("OAUTH_ENCRYPTION_KEY is invalid") from exc


def encrypt_token(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_token(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise TokenCryptoError("Unable to decrypt stored OAuth token") from exc
