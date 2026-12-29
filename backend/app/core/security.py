"""Cryptographic, password hashing (Argon2id), JWT, Fernet vault, and API key utilities."""

import base64
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings
from app.core.constants import API_KEY_DISPLAY_LEN, API_KEY_PREFIX

_hasher = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against an Argon2id hash without leaking timing."""
    try:
        return _hasher.verify(hashed_password, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def create_access_token(
    subject: str,
    organization_id: str,
    role: str,
    extra: dict[str, Any] | None = None,
) -> str:
    """Issue a signed short-lived JWT access token."""
    settings = get_settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "org_id": organization_id,
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(
            (now + timedelta(minutes=settings.security.access_token_expire_minutes)).timestamp()
        ),
        "jti": secrets.token_hex(16),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(
        payload, settings.security.jwt_secret_key, algorithm=settings.security.jwt_algorithm
    )


def create_refresh_token(
    subject: str, organization_id: str, session_id: str
) -> tuple[str, datetime]:
    """Issue a signed refresh token and return (token, expires_at)."""
    settings = get_settings()
    now = datetime.now(UTC)
    expires_at = now + timedelta(days=settings.security.refresh_token_expire_days)
    payload: dict[str, Any] = {
        "sub": subject,
        "org_id": organization_id,
        "sid": session_id,
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": secrets.token_hex(16),
    }
    token = jwt.encode(
        payload, settings.security.jwt_secret_key, algorithm=settings.security.jwt_algorithm
    )
    return token, expires_at


def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    """Decode and validate a JWT token, enforcing token type."""
    settings = get_settings()
    payload: dict[str, Any] = jwt.decode(
        token,
        settings.security.jwt_secret_key,
        algorithms=[settings.security.jwt_algorithm],
    )
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"Expected token type '{expected_type}'.")
    return payload


def hash_token(token: str) -> str:
    """Return SHA-256 hex digest of a token or API key for indexed storage."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verify_hash_constant_time(candidate: str, expected_hash: str) -> bool:
    """Constant-time hash verification."""
    return hmac.compare_digest(hash_token(candidate), expected_hash)


def generate_api_key() -> tuple[str, str, str]:
    """Generate a prefixed API key returning (plaintext, key_prefix, sha256_hash)."""
    raw = f"{API_KEY_PREFIX}{secrets.token_urlsafe(32)}"
    return raw, raw[:API_KEY_DISPLAY_LEN], hash_token(raw)


def _derive_fernet_key(secret: str) -> bytes:
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a secret string at rest using Fernet."""
    if not plaintext:
        return ""
    fernet = Fernet(_derive_fernet_key(get_settings().security.encryption_key))
    return fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt a Fernet-encrypted secret string."""
    if not ciphertext:
        return ""
    fernet = Fernet(_derive_fernet_key(get_settings().security.encryption_key))
    try:
        return fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Unable to decrypt stored secret with current ENCRYPTION_KEY.") from exc


def generate_opaque_token(nbytes: int = 32) -> str:
    """Generate a URL-safe opaque token for password reset or email verification."""
    return secrets.token_urlsafe(nbytes)
