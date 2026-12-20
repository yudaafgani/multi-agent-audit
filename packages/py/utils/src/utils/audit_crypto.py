import base64
import os
from urllib.parse import urlparse

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_AAD = b"audit-provider-credential"


class CredentialEncryptionError(ValueError):
    pass


class BaseUrlNotAllowed(ValueError):
    pass


def _kek_bytes(kek: str) -> bytes:
    try:
        key = base64.urlsafe_b64decode(kek + "=" * (-len(kek) % 4))
    except Exception as error:
        raise CredentialEncryptionError("invalid_encryption_key") from error
    if len(key) not in {16, 24, 32}:
        raise CredentialEncryptionError("invalid_encryption_key")
    return key


def encrypt_api_key(api_key: str, kek: str) -> str:
    if not api_key:
        raise CredentialEncryptionError("api_key_required")
    nonce = os.urandom(12)
    ciphertext = AESGCM(_kek_bytes(kek)).encrypt(nonce, api_key.encode("utf-8"), _AAD)
    return base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")


def decrypt_api_key(payload: str, kek: str) -> str:
    try:
        raw = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
        nonce, ciphertext = raw[:12], raw[12:]
        return AESGCM(_kek_bytes(kek)).decrypt(nonce, ciphertext, _AAD).decode("utf-8")
    except CredentialEncryptionError:
        raise
    except Exception as error:
        raise CredentialEncryptionError("decryption_failed") from error


def validate_base_url(base_url: str, allowed: str) -> str:
    parsed = urlparse(base_url)
    try:
        port = parsed.port
    except ValueError as error:
        raise BaseUrlNotAllowed("invalid_base_url") from error
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise BaseUrlNotAllowed("invalid_base_url")
    origin = f"https://{parsed.hostname}" + (f":{port}" if port else "")
    normalized = base_url.rstrip("/")
    allowed_origins: set[str] = set()
    for item in allowed.split(","):
        candidate = item.strip().rstrip("/")
        if not candidate:
            continue
        allowed_origins.add(candidate)
        allowed_parsed = urlparse(candidate)
        try:
            allowed_port = allowed_parsed.port
        except ValueError:
            continue
        if allowed_parsed.scheme == "https" and allowed_parsed.hostname:
            allowed_origins.add(f"https://{allowed_parsed.hostname}" + (f":{allowed_port}" if allowed_port else ""))
    if origin not in allowed_origins and normalized not in allowed_origins:
        raise BaseUrlNotAllowed("base_url_not_allowed")
    return normalized
