"""Password hashing, JWT access tokens, short-lived realtime tokens, and field encryption."""

from __future__ import annotations

import base64
import hashlib
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
from cryptography.fernet import Fernet, InvalidToken
from jose import JWTError, jwt

from app.core.config import Settings


class TokenError(Exception):
    """Raised when a JWT or realtime token is invalid or expired."""


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    subject: str,
    settings: Settings,
    expires_minutes: int | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    ttl = expires_minutes or settings.vela_access_token_ttl_minutes
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl)).timestamp()),
        "typ": "access",
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.vela_jwt_secret, algorithm=settings.vela_jwt_algorithm)


def create_realtime_ws_token(
    user_id: str,
    session_id: str,
    settings: Settings,
) -> tuple[str, int]:
    ttl = settings.vela_realtime_token_ttl_seconds
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": user_id,
        "sid": session_id,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=ttl)).timestamp()),
        "typ": "ws_session",
    }
    token = jwt.encode(payload, settings.vela_jwt_secret, algorithm=settings.vela_jwt_algorithm)
    return token, ttl


def decode_token(token: str, settings: Settings, expected_type: str = "access") -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            settings.vela_jwt_secret,
            algorithms=[settings.vela_jwt_algorithm],
        )
    except JWTError as exc:
        raise TokenError(f"Invalid or expired token: {exc}") from exc

    if payload.get("typ") != expected_type:
        raise TokenError(f"Unexpected token type; expected '{expected_type}'")
    if not payload.get("sub"):
        raise TokenError("Token missing subject claim")
    return payload


def _derive_fernet_key(settings: Settings) -> bytes:
    if settings.vela_encryption_key:
        raw = settings.vela_encryption_key.encode("utf-8")
        try:
            Fernet(raw)
            return raw
        except (ValueError, TypeError):
            pass
    digest = hashlib.sha256(settings.vela_jwt_secret.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt_sensitive_text(plaintext: str, settings: Settings) -> str:
    fernet = Fernet(_derive_fernet_key(settings))
    return fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_sensitive_text(ciphertext: str, settings: Settings) -> str:
    fernet = Fernet(_derive_fernet_key(settings))
    try:
        return fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return ciphertext
