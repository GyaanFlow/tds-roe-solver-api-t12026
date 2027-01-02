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


def attest_response(
    email: str,
    nonce: str | None,
    service: str = "default",
    key: str | None = None,
) -> dict[str, Any] | tuple[dict[str, Any], int]:
    if not nonce:
        return {"error": "nonce parameter required"}, 400
    # A key supplied directly (e.g. embedded in the submitted URL) wins, so the
    # proof is stateless and survives any container restart/redeploy. Falls back
    # to the in-memory key registered via POST /config.
    k = (key or "").strip() or get_attest_key(email, service)
    if not k:
        return {"error": "ATTEST_KEY_NOT_SET", "hint": f"POST /config with {{\"attest_key_{service}\": \"...\"}}"}, 400
    return {"proof": hmac_sha256_hex(k, nonce)}


def extract_embedded_key(request: Any) -> str | None:
    """Read an attest key embedded in the URL (path segment or ?k=), URL-decoded."""
    import urllib.parse

    emb = None
    try:
        emb = request.path_params.get("attest_key")
    except Exception:
        emb = None
    if not emb:
        try:
            emb = request.query_params.get("k") or request.query_params.get("attest_key")
        except Exception:
            emb = None
    if not emb:
        return None
    try:
        return urllib.parse.unquote(str(emb))
    except Exception:
        return str(emb)
