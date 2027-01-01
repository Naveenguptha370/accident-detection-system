"""Password hashing, JWT lifecycle, and RTSP credential encryption."""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import bcrypt
from jose import JWTError, jwt

from app.core.config import get_settings

_RTSP_CRED_PATTERN = re.compile(r"(?P<scheme>rtsps?://)(?P<creds>[^/@\s]+@)", re.IGNORECASE)


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    subject: str,
    role: str,
    extra_claims: Optional[Dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed JWT access token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload: Dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_hex(12),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(subject: str, role: str) -> str:
    """Create a signed JWT refresh token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=settings.refresh_token_expire_days)
    payload: Dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_hex(16),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str, expected_type: Optional[str] = None) -> Dict[str, Any]:
    """Decode and validate a JWT token."""
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise ValueError(f"Invalid or expired token: {exc}") from exc

    if expected_type and payload.get("type") != expected_type:
        raise ValueError(f"Invalid token type; expected '{expected_type}'")
    if not payload.get("sub"):
        raise ValueError("Token missing subject claim")
    return payload


def generate_reset_token() -> tuple[str, str]:
    """Generate a URL-safe password reset token and its SHA-256 hash."""
    raw = secrets.token_urlsafe(32)
    return raw, hash_token(raw)


def hash_token(raw_token: str) -> str:
    """Return SHA-256 hex digest of a token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _derive_stream_key() -> bytes:
    """Derive a deterministic 32-byte key from configuration."""
    settings = get_settings()
    material = settings.credential_encryption_key or settings.secret_key
    return hashlib.sha256(material.encode("utf-8")).digest()


def _xor_keystream(data: bytes, nonce: bytes, key: bytes) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < len(data):
        block = hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest()
        out.extend(block)
        counter += 1
    return bytes(a ^ b for a, b in zip(data, out[: len(data)]))


def encrypt_stream_url(url: str) -> str:
    """Encrypt a camera stream URL so RTSP credentials are never stored in plaintext."""
    if not url:
        return ""
    try:
        from cryptography.fernet import Fernet

        key_b64 = base64.urlsafe_b64encode(_derive_stream_key())
        token = Fernet(key_b64).encrypt(url.encode("utf-8")).decode("utf-8")
        return f"fernet:{token}"
    except ImportError:
        key = _derive_stream_key()
        nonce = secrets.token_bytes(16)
        ciphertext = _xor_keystream(url.encode("utf-8"), nonce, key)
        mac = hmac.new(key, nonce + ciphertext, hashlib.sha256).digest()
        blob = base64.urlsafe_b64encode(nonce + mac + ciphertext).decode("utf-8")
        return f"hmac:{blob}"


def decrypt_stream_url(encrypted: str) -> str:
    """Decrypt a previously encrypted camera stream URL."""
    if not encrypted:
        return ""
    if encrypted.startswith("fernet:"):
        from cryptography.fernet import Fernet

        key_b64 = base64.urlsafe_b64encode(_derive_stream_key())
        return Fernet(key_b64).decrypt(encrypted[7:].encode("utf-8")).decode("utf-8")
    if encrypted.startswith("hmac:"):
        raw = base64.urlsafe_b64decode(encrypted[5:].encode("utf-8"))
        nonce, mac, ciphertext = raw[:16], raw[16:48], raw[48:]
        key = _derive_stream_key()
        expected_mac = hmac.new(key, nonce + ciphertext, hashlib.sha256).digest()
        if not hmac.compare_digest(mac, expected_mac):
            raise ValueError("Encrypted stream URL integrity check failed")
        return _xor_keystream(ciphertext, nonce, key).decode("utf-8")
    return encrypted


def mask_rtsp_credentials(url: str) -> str:
    """Redact username/password credentials from RTSP URLs before returning or logging."""
    if not url:
        return ""
    return _RTSP_CRED_PATTERN.sub(r"\g<scheme>***:***@", url)
