import base64
import os

import pytest

from utils.audit_crypto import (
    BaseUrlNotAllowed,
    CredentialEncryptionError,
    decrypt_api_key,
    encrypt_api_key,
    validate_base_url,
)


def _kek() -> str:
    return base64.urlsafe_b64encode(os.urandom(32)).decode("ascii")


def test_encryption_roundtrip() -> None:
    kek = _kek()
    encrypted = encrypt_api_key("secret-api-key", kek)

    assert encrypted != "secret-api-key"
    assert decrypt_api_key(encrypted, kek) == "secret-api-key"


def test_wrong_kek_fails() -> None:
    encrypted = encrypt_api_key("secret-api-key", _kek())

    with pytest.raises(CredentialEncryptionError):
        decrypt_api_key(encrypted, _kek())


def test_base_url_allowlist() -> None:
    allowed = "https://api.openai.com/v1,https://provider.example/v1"

    assert validate_base_url("https://api.openai.com/v1", allowed) == "https://api.openai.com/v1"
    assert validate_base_url("https://provider.example/v1/chat", allowed) == "https://provider.example/v1/chat"

    with pytest.raises(BaseUrlNotAllowed):
        validate_base_url("http://provider.example/v1", allowed)
    with pytest.raises(BaseUrlNotAllowed):
        validate_base_url("https://evil.example/v1", allowed)
    with pytest.raises(BaseUrlNotAllowed):
        validate_base_url("https://user:pass@provider.example/v1", allowed)
