"""Q8 — Codebreaker: Bulls & Cows minimax solver endpoint."""
from __future__ import annotations

from itertools import permutations
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from T32026.GA8.svc_common import attest_response, extract_embedded_key

router = APIRouter()

# precompute all 5040 possible 4-distinct-digit codes (0-9)
ALL_CODES: list[tuple[int, ...]] = list(permutations(range(10), 4))


def _email(request: Request, email: str | None = None) -> str:
    return str(email or request.scope.get("tenant_email") or request.query_params.get("email") or "").strip().lower()


def _score(secret: tuple[int, ...], guess: tuple[int, ...]) -> tuple[int, int]:
    bulls = sum(s == g for s, g in zip(secret, guess))
    cows = sum(min(secret.count(d), guess.count(d)) for d in set(guess)) - bulls
    return bulls, cows


def _filter_candidates(candidates: list[tuple[int, ...]], guess: tuple[int, ...],
                        bulls: int, cows: int) -> list[tuple[int, ...]]:
    return [c for c in candidates if _score(c, guess) == (bulls, cows)]


def _best_guess(candidates: list[tuple[int, ...]]) -> list[int]:
    """Pick the guess that minimizes the worst-case remaining candidates."""
    if len(candidates) <= 2:
        return list(candidates[0])

    # for small candidate sets, try all candidates as guesses
    # for larger sets, also try some non-candidate guesses
    guess_pool = candidates if len(candidates) <= 20 else candidates[:100]

    best_guess = candidates[0]
    best_worst = len(candidates)

    for g in guess_pool:
        buckets: dict[tuple[int, int], int] = {}
        for c in candidates:
            key = _score(c, g)
            buckets[key] = buckets.get(key, 0) + 1
        worst = max(buckets.values())
        if worst < best_worst:
            best_worst = worst
            best_guess = g

    return list(best_guess)


@router.post("/guess")
async def guess(request: Request, email: str | None = None):
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"error": "invalid JSON"})

    spec = body.get("spec", {})
    history = body.get("history", [])

    length = spec.get("length", 4)
    symbols = spec.get("symbols", list(range(10)))
    distinct = spec.get("distinct", True)

    if length == 4 and set(symbols) == set(range(10)) and distinct:
        candidates = list(ALL_CODES)
    else:
        from itertools import permutations as perm, product
        if distinct:
            candidates = list(perm(symbols, length))
        else:
            candidates = [c for c in product(symbols, repeat=length)]

    # filter by history
    for entry in history:
        g = tuple(entry.get("guess", []))
        b = int(entry.get("bulls", 0))
        c = int(entry.get("cows", 0))
        candidates = _filter_candidates(candidates, g, b, c)

    if not candidates:
        return {"guess": list(range(length))}

    if not history:
        # optimal first guess for standard 4-digit: (0,1,2,3) is fine
        return {"guess": [0, 1, 2, 3]}

    return {"guess": _best_guess(candidates)}


@router.get("/attest")
async def attest(request: Request, nonce: str | None = None, email: str | None = None):
    student = _email(request, email)
    result = attest_response(student, nonce, "q8", key=extract_embedded_key(request))
    if isinstance(result, tuple):
        return JSONResponse(status_code=result[1], content=result[0])
    return result
