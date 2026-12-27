"""GA8 routes: health, info, config, solvers, service endpoints, code generation."""
from __future__ import annotations

import re
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from T32026.GA8 import solvers
from T32026.GA8.svc_common import set_attest_key, get_attest_key
from T32026.GA8.svc_ledger import router as ledger_router
from T32026.GA8.svc_merkle import router as merkle_router
from T32026.GA8.svc_codebreak import router as codebreak_router

router = APIRouter()
EMAIL_RE = re.compile(r"[^\s@/]+@[^\s@/]+\.[^\s@/]+")


def _email(request: Request, email: str | None = None) -> str:
    return str(email or request.scope.get("tenant_email") or request.query_params.get("email") or "").strip().lower()


def _bad_email(email: str) -> JSONResponse | None:
    if not email or len(email) > 254 or not EMAIL_RE.fullmatch(email):
        return JSONResponse(status_code=400, content={"error": "VALID_EMAIL_REQUIRED"})
    return None


# ---- Health ----
@router.get("/health")
async def health():
    return {"status": "ok", "service": "t3ga8", "questions": list(solvers.QUESTIONS)}


# ---- Info ----
@router.get("/{email}/info")
@router.get("/info", include_in_schema=False)
async def info(request: Request, email: str | None = None):
    student = _email(request, email)
    if (bad := _bad_email(student)):
        return bad
    out = {}
    for qid, q in solvers.QUESTIONS.items():
        entry: dict[str, Any] = {
            "id": q["id"], "title": q["title"], "weight": q["weight"], "kind": q["kind"],
            "description": q["description"],
        }
        if q["kind"] == "service":
            entry["attest_key_set"] = get_attest_key(student) is not None
        out[qid] = entry
    return out


# ---- Config: set attest key ----
@router.post("/{email}/config")
@router.post("/config", include_in_schema=False)
async def config(request: Request, email: str | None = None):
    student = _email(request, email)
    if (bad := _bad_email(student)):
        return bad
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"error": "invalid JSON"})
    key = body.get("attest_key", "")
    if not key or not isinstance(key, str) or len(key) < 8:
        return JSONResponse(status_code=400, content={"error": "attest_key must be at least 8 characters"})
    set_attest_key(student, key)
    return {"ok": True, "email": student, "attest_key_set": True}


# ---- Solvers (exam server interaction) ----
@router.post("/{email}/solve/{qid}")
@router.post("/solve/{qid}", include_in_schema=False)
async def solve(request: Request, qid: str, email: str | None = None):
    student = _email(request, email)
    if (bad := _bad_email(student)):
        return bad

    qid = qid.lower()
    valid_solvers = ("q1", "q2", "q3", "q4", "q5", "q10")
    if qid not in valid_solvers:
        return JSONResponse(status_code=400, content={
            "error": "SOLVER_NOT_AVAILABLE",
            "valid_solvers": list(valid_solvers),
            "hint": "Q6/Q7/Q8 are hosted services — use the svc/ endpoints directly. "
                    "Q9 is at /{email}/skill (GET the hosted SKILL.md).",
        })

    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"error": "invalid JSON, need {quizSign}"})

    quiz_sign = body.get("quizSign", body.get("quiz_sign", ""))
    quiz = body.get("quiz", "")

    if not quiz_sign:
        return JSONResponse(status_code=400, content={"error": "quizSign required in request body"})

    if qid == "q5":
        ai_pipe_token = body.get("aiPipeToken", body.get("ai_pipe_token", ""))
        try:
            result = await solvers.solve_spec(student, quiz_sign, quiz, ai_pipe_token)
        except Exception as e:
            return JSONResponse(status_code=502, content={"error": f"Solver failed: {e}"})
    elif qid == "q10":
        try:
            result = await solvers.solve_tiniest(student, quiz_sign, quiz)
        except Exception as e:
            return JSONResponse(status_code=502, content={"error": f"Solver failed: {e}"})
    else:
        solver_fn = {
            "q1": solvers.solve_burn,
            "q2": solvers.solve_phish,
            "q3": solvers.solve_research,
            "q4": solvers.solve_formal,
        }.get(qid)
        try:
            result = await solver_fn(student, quiz_sign, quiz)
        except Exception as e:
            return JSONResponse(status_code=502, content={"error": f"Solver failed: {e}"})

    return {"question": qid, "id": solvers.QUESTIONS[qid]["id"], **result}


# ---- Code generators ----
@router.get("/{email}/code/{qid}")
@router.get("/code/{qid}", include_in_schema=False)
async def code_gen(request: Request, qid: str, email: str | None = None):
    student = _email(request, email)
    if (bad := _bad_email(student)):
        return bad

    qid = qid.lower()
    attest_key = get_attest_key(student) or "YOUR_ATTEST_KEY"

    if qid == "q6":
        files = solvers.gen_ledger_code(attest_key)
        return {"question": "q6", "files": list(files.keys()), **files}
    elif qid == "q7":
        files = solvers.gen_merkle_code(attest_key)
        return {"question": "q7", "files": list(files.keys()), **files}
    elif qid == "q8":
        files = solvers.gen_codebreaker_code(attest_key)
        return {"question": "q8", "files": list(files.keys()), **files}
    else:
        return JSONResponse(status_code=404, content={
            "error": "NO_CODE_GENERATOR", "valid": ["q6", "q7", "q8"]})


# ---- Code file download ----
@router.get("/{email}/files/{qid}/{name}")
@router.get("/files/{qid}/{name}", include_in_schema=False)
async def file(request: Request, qid: str, name: str, email: str | None = None):
    student = _email(request, email)
    if (bad := _bad_email(student)):
        return bad

    qid = qid.lower()
    attest_key = get_attest_key(student) or "YOUR_ATTEST_KEY"

    gen_map = {"q6": solvers.gen_ledger_code, "q7": solvers.gen_merkle_code, "q8": solvers.gen_codebreaker_code}
    if qid not in gen_map:
        return JSONResponse(status_code=404, content={"error": "NO_SUCH_FILE"})

    files = gen_map[qid](attest_key)
    # normalize name: worker.js -> worker_js
    key = name.replace(".", "_").replace("-", "_").lower()
    if key not in files:
        return JSONResponse(status_code=404, content={"error": "NO_SUCH_FILE", "available": list(files.keys())})
    return PlainTextResponse(files[key])


# ---- Q9: Skill Quest — hosted SKILL.md and transcript search ----
_transcript_index: list[dict] = []


def _get_base_url(request: Request) -> str:
    """Get the base URL for skill generation."""
    # check for X-Forwarded headers (behind proxy)
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    host = request.headers.get("x-forwarded-host", request.headers.get("host", ""))
    if host:
        return f"{proto}://{host}"
    return str(request.base_url).rstrip("/")


@router.get("/{email}/skill")
@router.get("/skill", include_in_schema=False)
async def get_skill(request: Request, email: str | None = None):
    student = _email(request, email)
    base = _get_base_url(request)
    # strip /skill from path to get the mount prefix
    path = str(request.url.path)
    prefix = path.rsplit("/skill", 1)[0]
    skill_base = f"{base}{prefix}"
    skill_md = solvers.gen_skill_md(skill_base)
    return PlainTextResponse(skill_md, media_type="text/markdown")


@router.get("/{email}/q9/search")
@router.get("/q9/search", include_in_schema=False)
async def q9_search(request: Request, q: str = "", limit: int = 5, email: str | None = None):
    """Search TDS video transcripts. Used by the SKILL.md agent."""
    if not q:
        return JSONResponse(status_code=400, content={"error": "q parameter required"})

    keywords = q.lower().split()
    results = []

    for entry in _transcript_index:
        text = entry.get("text", "").lower()
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            results.append({**entry, "_score": score})

    results.sort(key=lambda x: x["_score"], reverse=True)
    out = []
    for r in results[:limit]:
        out.append({
            "video_id": r.get("video_id", ""),
            "timestamp_seconds": r.get("timestamp", 0),
            "title": r.get("title", ""),
            "snippet": r.get("text", "")[:200],
        })

    return {"query": q, "count": len(out), "results": out}


@router.post("/{email}/q9/index")
@router.post("/q9/index", include_in_schema=False)
async def q9_index(request: Request, email: str | None = None):
    """Upload transcript index entries. Body: {entries: [{video_id, title, timestamp, text}]}."""
    global _transcript_index
    student = _email(request, email)
    if (bad := _bad_email(student)):
        return bad
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"error": "invalid JSON"})
    entries = body.get("entries", [])
    if not entries:
        return JSONResponse(status_code=400, content={"error": "entries array required"})
    _transcript_index.extend(entries)
    return {"ok": True, "total_entries": len(_transcript_index)}


# ---- Mount service sub-routers ----
# These are the actual endpoints the grader calls for Q6/Q7/Q8.
# Mounted under /{email}/svc/q6, /{email}/svc/q7, /{email}/svc/q8
# and also /svc/q6, /svc/q7, /svc/q8 (using tenant_email from middleware).
for prefix in ["/{email}/svc/q6", "/svc/q6"]:
    router.include_router(ledger_router, prefix=prefix, tags=["Q6 Ledger Service"])
for prefix in ["/{email}/svc/q7", "/svc/q7"]:
    router.include_router(merkle_router, prefix=prefix, tags=["Q7 Merkle Service"])
for prefix in ["/{email}/svc/q8", "/svc/q8"]:
    router.include_router(codebreak_router, prefix=prefix, tags=["Q8 Codebreaker Service"])
