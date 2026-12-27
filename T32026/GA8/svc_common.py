"""Shared helpers for GA8 hosted services (Q6/Q7/Q8)."""
from __future__ import annotations

import hashlib
import hmac
import threading
from typing import Any

_lock = threading.Lock()
_attest_keys: dict[str, str] = {}  # email -> attest_key


def set_attest_key(email: str, key: str) -> None:
    with _lock:
        _attest_keys[email.lower().strip()] = key


def get_attest_key(email: str) -> str | None:
    with _lock:
        return _attest_keys.get(email.lower().strip())


def hmac_sha256_hex(key: str, nonce: str) -> str:
    return hmac.new(key.encode(), nonce.encode(), hashlib.sha256).hexdigest()


def attest_response(email: str, nonce: str | None) -> dict[str, Any] | tuple[dict[str, Any], int]:
    if not nonce:
        return {"error": "nonce parameter required"}, 400
    key = get_attest_key(email)
    if not key:
        return {"error": "ATTEST_KEY_NOT_SET", "hint": "POST /config with {\"attest_key\": \"...\"}"}, 400
    return {"proof": hmac_sha256_hex(key, nonce)}
