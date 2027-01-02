"""Q6 — Durable Ledger: exactly-once idempotent ledger service."""
from __future__ import annotations

import threading
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from T32026.GA8.svc_common import attest_response, extract_embedded_key

router = APIRouter()
_lock = threading.Lock()

# state keyed by (email, run_id)
_balances: dict[tuple[str, str], dict[str, int]] = {}
# idempotency keys: (email, run_id, key) -> balance snapshot at time of first apply
_applied: dict[tuple[str, str, str], int] = {}


def _email(request: Request, email: str | None = None) -> str:
    return str(email or request.scope.get("tenant_email") or request.query_params.get("email") or "").strip().lower()


@router.post("/apply")
async def apply(request: Request, email: str | None = None):
    student = _email(request, email)
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"error": "invalid JSON"})

    run_id = body.get("run_id")
    key = body.get("key")
    op = body.get("op") or {}
    account = op.get("account")
    delta = op.get("delta")

    if not run_id or not key:
        return JSONResponse(status_code=400, content={"error": "run_id and key required"})
    if not account:
        return JSONResponse(status_code=400, content={"error": "op.account required"})

    idem_key = (student, str(run_id), str(key))

    with _lock:
        # initialize run state if needed
        run_key = (student, str(run_id))
        if run_key not in _balances:
            _balances[run_key] = {}

        bal = _balances[run_key]

        if idem_key in _applied:
            return {"balance": bal.get(str(account), 0), "applied": False}

        # first time seeing this key: apply the operation
        try:
            d = int(delta) if delta is not None else 0
        except (ValueError, TypeError):
            d = 0

        acct = str(account)
        bal[acct] = bal.get(acct, 0) + d
        _applied[idem_key] = bal[acct]

    return {"balance": bal[acct], "applied": True}


@router.get("/state")
async def state(request: Request, run_id: str = "", email: str | None = None):
    student = _email(request, email)
    if not run_id:
        return JSONResponse(status_code=400, content={"error": "run_id required"})
    with _lock:
        bal = _balances.get((student, run_id), {})
    return {"balances": dict(bal)}


@router.get("/attest")
async def attest(request: Request, nonce: str | None = None, email: str | None = None):
    student = _email(request, email)
    result = attest_response(student, nonce, "q6", key=extract_embedded_key(request))
    if isinstance(result, tuple):
        return JSONResponse(status_code=result[1], content=result[0])
    return result
