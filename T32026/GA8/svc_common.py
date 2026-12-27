"""Shared helpers for GA8 hosted services (Q6/Q7/Q8)."""
from __future__ import annotations

import hashlib
import hmac
import threading
from typing import Any

_lock = threading.Lock()
_attest_keys: dict[str, dict[str, str]] = {}  # email -> {service: key}


def set_attest_key(email: str, key: str, service: str = "default") -> None:
    e = email.lower().strip()
    with _lock:
        if e not in _attest_keys:
            _attest_keys[e] = {}
        _attest_keys[e][service] = key


def get_attest_key(email: str, service: str = "default") -> str | None:
    e = email.lower().strip()
    with _lock:
        keys = _attest_keys.get(e, {})
        return keys.get(service) or keys.get("default")


def hmac_sha256_hex(key: str, nonce: str) -> str:
    return hmac.new(key.encode(), nonce.encode(), hashlib.sha256).hexdigest()


def attest_response(email: str, nonce: str | None, service: str = "default") -> dict[str, Any] | tuple[dict[str, Any], int]:
    if not nonce:
        return {"error": "nonce parameter required"}, 400
    key = get_attest_key(email, service)
    if not key:
        return {"error": "ATTEST_KEY_NOT_SET", "hint": f"POST /config with {{\"attest_key_{service}\": \"...\"}}"}, 400
    return {"proof": hmac_sha256_hex(key, nonce)}
