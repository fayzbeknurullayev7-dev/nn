"""Symmetric encryption for secrets at rest (e.g. provider API keys).

Uses Fernet (AES-128-CBC + HMAC). The key comes from settings.ENCRYPTION_KEY.
In development a key is generated on the fly (not persisted) so the app still
boots; in production a stable key MUST be supplied via the environment.
"""
from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _load_fernet() -> Fernet:
    key = settings.encryption_key.strip()
    if not key:
        if settings.is_production:
            raise RuntimeError("ENCRYPTION_KEY must be set in production.")
        key = Fernet.generate_key().decode()
        logger.warning("ENCRYPTION_KEY not set; using ephemeral dev key.")
    return Fernet(key.encode())


_fernet = _load_fernet()


def encrypt(plaintext: str) -> str:
    return _fernet.encrypt(plaintext.encode()).decode()


def decrypt(token: str) -> str:
    try:
        return _fernet.decrypt(token.encode()).decode()
    except InvalidToken as exc:  # pragma: no cover - defensive
        raise ValueError("Failed to decrypt value (key mismatch?).") from exc
