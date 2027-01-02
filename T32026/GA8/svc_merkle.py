"""Q7 — Merkle Vault: RFC 6962 append-only Merkle tree."""
from __future__ import annotations

import hashlib
import threading

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from T32026.GA8.svc_common import attest_response, extract_embedded_key

router = APIRouter()
_lock = threading.Lock()

# per (email, run_id): list of leaf data strings
_logs: dict[tuple[str, str], list[str]] = {}


def _email(request: Request, email: str | None = None) -> str:
    return str(email or request.scope.get("tenant_email") or request.query_params.get("email") or "").strip().lower()


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def leaf_hash(data: str) -> str:
    return _sha256(b"\x00" + data.encode("utf-8"))


def _node_hash(left: str, right: str) -> str:
    return _sha256(b"\x01" + bytes.fromhex(left) + bytes.fromhex(right))


def _largest_power_of_2_below(n: int) -> int:
    """Largest power of 2 strictly less than n."""
    if n <= 1:
        return 0
    p = 1
    while p * 2 < n:
        p *= 2
    return p


def _merkle_root(hashes: list[str]) -> str:
    """RFC 6962 §2.1 Merkle tree root."""
    n = len(hashes)
    if n == 0:
        return _sha256(b"")
    if n == 1:
        return hashes[0]
    k = _largest_power_of_2_below(n)
    left = _merkle_root(hashes[:k])
    right = _merkle_root(hashes[k:])
    return _node_hash(left, right)


def _audit_path(hashes: list[str], index: int) -> list[str]:
    """RFC 6962 §2.1.1 inclusion proof (audit path)."""
    n = len(hashes)
    if n <= 1:
        return []
    k = _largest_power_of_2_below(n)
    if index < k:
        path = _audit_path(hashes[:k], index)
        path.append(_merkle_root(hashes[k:]))
    else:
        path = _audit_path(hashes[k:], index - k)
        path.append(_merkle_root(hashes[:k]))
    return path


@router.post("/reset")
async def reset(request: Request, email: str | None = None):
    student = _email(request, email)
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"error": "invalid JSON"})

    run_id = body.get("run_id")
    if not run_id:
        return JSONResponse(status_code=400, content={"error": "run_id required"})

    with _lock:
        _logs[(student, str(run_id))] = []
    return {"ok": True}


@router.post("/append")
async def append(request: Request, email: str | None = None):
    student = _email(request, email)
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"error": "invalid JSON"})

    run_id = body.get("run_id")
    data = body.get("data")
    if not run_id:
        return JSONResponse(status_code=400, content={"error": "run_id required"})
    if data is None:
        return JSONResponse(status_code=400, content={"error": "data required"})

    data_str = str(data)
    lh = leaf_hash(data_str)

    with _lock:
        key = (student, str(run_id))
        if key not in _logs:
            _logs[key] = []
        log = _logs[key]
        idx = len(log)
        log.append(data_str)
        all_hashes = [leaf_hash(d) for d in log]
        root = _merkle_root(all_hashes)

    return {"index": idx, "leaf_hash": lh, "root": root}


@router.get("/proof")
async def proof(request: Request, run_id: str = "", index: str = "", email: str | None = None):
    student = _email(request, email)
    if not run_id:
        return JSONResponse(status_code=400, content={"error": "run_id required"})

    try:
        idx = int(index)
    except (ValueError, TypeError):
        return JSONResponse(status_code=400, content={"error": "index must be an integer"})

    with _lock:
        key = (student, str(run_id))
        log = _logs.get(key, [])
        size = len(log)
        if idx < 0 or idx >= size:
            return JSONResponse(status_code=400, content={"error": f"index {idx} out of range (size={size})"})
        all_hashes = [leaf_hash(d) for d in log]
        lh = all_hashes[idx]
        root = _merkle_root(all_hashes)
        path = _audit_path(all_hashes, idx)

    return {"leaf_hash": lh, "root": root, "audit_path": path}


@router.get("/attest")
async def attest(request: Request, nonce: str | None = None, email: str | None = None):
    student = _email(request, email)
    result = attest_response(student, nonce, "q7", key=extract_embedded_key(request))
    if isinstance(result, tuple):
        return JSONResponse(status_code=result[1], content=result[0])
    return result
