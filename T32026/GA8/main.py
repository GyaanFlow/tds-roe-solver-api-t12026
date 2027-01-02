"""GA8 routes: health, info, config, solvers, service endpoints, code generation."""
from __future__ import annotations

import json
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


# ---- Static solver integration ----
@router.get("/{email}/api")
@router.get("/api", include_in_schema=False)
async def solver_api(request: Request, email: str | None = None):
    """Returns all info a static solver needs to integrate GA8 live APIs.

    Static solvers call this once to get service URLs and solver endpoints,
    then render buttons/forms for each question.
    """
    student = _email(request, email)
    if (bad := _bad_email(student)):
        return bad

    base = _get_base_url(request)
    path = str(request.url.path)
    prefix = path.rsplit("/api", 1)[0]
    api_base = f"{base}{prefix}"

    questions = []
    for qid, q in solvers.QUESTIONS.items():
        entry: dict[str, Any] = {
            "qid": qid,
            "id": q["id"],
            "title": q["title"],
            "weight": q["weight"],
            "kind": q["kind"],
            "description": q["description"],
        }

        if q["kind"] == "service":
            if qid == "q9":
                entry["skill_url"] = f"{api_base}/{student}/skill"
                entry["search_url"] = f"{api_base}/{student}/q9/search?q={{keywords}}"
                entry["submit_value"] = entry["skill_url"]
                entry["usage"] = "Submit the skill_url to the exam page."
            else:
                svc_url = f"{api_base}/{student}/svc/{qid}"
                entry["service_url"] = svc_url
                entry["submit_value"] = svc_url
                entry["attest_test"] = f"{svc_url}/attest?nonce=test"
                entry["usage"] = "Submit the service_url to the exam page."
        elif q["kind"] == "solve":
            entry["solver_url"] = f"{api_base}/{student}/solve/{qid}"
            entry["method"] = "POST"
            entry["body"] = {"quizSign": "<from exam page URL>"}
            if qid == "q5":
                entry["body"]["aiPipeToken"] = "<from aipipe.org>"
            entry["usage"] = "POST quizSign to solver_url. Response contains the answer JSON."

        questions.append(entry)

    return {
        "email": student,
        "api_base": api_base,
        "config_url": f"{api_base}/{student}/config",
        "attest_key_set": get_attest_key(student) is not None,
        "questions": questions,
        "integration_guide": {
            "step1": "Call POST /config with {attest_key} to set your attest key (for Q6/Q7/Q8).",
            "step2": "For Q6/Q7/Q8: submit the service_url directly to the exam page.",
            "step3": "For Q9: submit the skill_url to the exam page.",
            "step4": "For Q1-Q5,Q10: POST {quizSign} to the solver_url, get the answer JSON back.",
            "cors": "All endpoints support CORS from any origin.",
        },
    }


def _get_base_url(request: Request) -> str:
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    host = request.headers.get("x-forwarded-host", request.headers.get("host", ""))
    if host:
        return f"{proto}://{host}"
    return str(request.base_url).rstrip("/")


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
    # Support per-service keys: attest_key_q6, attest_key_q7, attest_key_q8
    # Also accept a single attest_key as fallback for all services
    set_count = 0
    for svc in ("q6", "q7", "q8"):
        svc_key = body.get(f"attest_key_{svc}", "")
        if svc_key and isinstance(svc_key, str) and len(svc_key) >= 8:
            set_attest_key(student, svc_key, svc)
            set_count += 1

    # Fallback: single attest_key sets "default" (used if per-service key missing)
    key = body.get("attest_key", "")
    if key and isinstance(key, str) and len(key) >= 8:
        set_attest_key(student, key, "default")
        set_count += 1

    if set_count == 0:
        return JSONResponse(status_code=400, content={
            "error": "Provide attest_key (shared) or attest_key_q6/q7/q8 (per-service), min 8 chars"
        })
    return {"ok": True, "email": student, "keys_set": set_count}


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
    elif qid == "q4":
        # Prefer the brief the browser already fetched (same-origin) over an
        # unreliable server-side call to the exam host.
        brief_data = body.get("brief") or body.get("brief_data") or None
        if isinstance(brief_data, str):
            try:
                brief_data = json.loads(brief_data)
            except Exception:
                brief_data = None
        try:
            result = await solvers.solve_formal(student, quiz_sign, quiz, brief_data=brief_data)
        except Exception as e:
            return JSONResponse(status_code=502, content={"error": f"Solver failed: {e}"})
    else:
        solver_fn = {
            "q1": solvers.solve_burn,
            "q2": solvers.solve_phish,
            "q3": solvers.solve_research,
        }.get(qid)
        try:
            result = await solver_fn(student, quiz_sign, quiz)
        except Exception as e:
            return JSONResponse(status_code=502, content={"error": f"Solver failed: {e}"})

    # For Q4, fill model_url to point at the hosted per-instance model.
    # Build it with the student email explicitly — the tenant middleware rewrites
    # the live path (stripping the email), so deriving it from request.url.path
    # would drop the tenant segment and the grader would get a 400.
    if qid == "q4" and isinstance(result, dict) and isinstance(result.get("answer"), dict):
        from urllib.parse import quote
        base = _get_base_url(request)
        result["answer"]["model_url"] = f"{base}/t3ga8/{quote(student, safe='')}/q4/model"

    return {"question": qid, "id": solvers.QUESTIONS[qid]["id"], **result}


# ---- Q4 model hosting (public raw model URL for the certificate) ----
@router.get("/{email}/q4/model")
@router.get("/q4/model", include_in_schema=False)
async def q4_model(request: Request, email: str | None = None):
    student = _email(request, email)
    if (bad := _bad_email(student)):
        return bad
    cached = solvers.get_q4_model(student)
    if not cached:
        return PlainTextResponse(
            "% No model generated yet. POST /solve/q4 with your quizSign first.",
            status_code=404,
        )
    return PlainTextResponse(cached["model"], media_type="text/plain; charset=utf-8")


# ---- Code generators ----
@router.get("/{email}/code/{qid}")
@router.get("/code/{qid}", include_in_schema=False)
async def code_gen(request: Request, qid: str, email: str | None = None):
    student = _email(request, email)
    if (bad := _bad_email(student)):
        return bad

    qid = qid.lower()

    if qid == "q6":
        key = get_attest_key(student, "q6") or "YOUR_ATTEST_KEY"
        files = solvers.gen_ledger_code(key)
        return {"question": "q6", "files": list(files.keys()), **files}
    elif qid == "q7":
        key = get_attest_key(student, "q7") or "YOUR_ATTEST_KEY"
        files = solvers.gen_merkle_code(key)
        return {"question": "q7", "files": list(files.keys()), **files}
    elif qid == "q8":
        key = get_attest_key(student, "q8") or "YOUR_ATTEST_KEY"
        files = solvers.gen_codebreaker_code(key)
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

    gen_map = {"q6": solvers.gen_ledger_code, "q7": solvers.gen_merkle_code, "q8": solvers.gen_codebreaker_code}
    if qid not in gen_map:
        return JSONResponse(status_code=404, content={"error": "NO_SUCH_FILE"})

    svc_key = get_attest_key(student, qid) or "YOUR_ATTEST_KEY"
    files = gen_map[qid](svc_key)
    # normalize name: worker.js -> worker_js
    key = name.replace(".", "_").replace("-", "_").lower()
    if key not in files:
        return JSONResponse(status_code=404, content={"error": "NO_SUCH_FILE", "available": list(files.keys())})
    return PlainTextResponse(files[key])


# ---- Q9: Skill Quest — hosted SKILL.md and transcript search ----
_transcript_index: list[dict] = []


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
# The "/k/{attest_key}" variants let the submitted URL carry the attest key, so
# /attest is stateless and survives any container restart/redeploy (no reliance
# on the in-memory key store). The plain variants remain for backward compat.
for prefix in ["/{email}/svc/q6/k/{attest_key}", "/svc/q6/k/{attest_key}", "/{email}/svc/q6", "/svc/q6"]:
    router.include_router(ledger_router, prefix=prefix, tags=["Q6 Ledger Service"])
for prefix in ["/{email}/svc/q7/k/{attest_key}", "/svc/q7/k/{attest_key}", "/{email}/svc/q7", "/svc/q7"]:
    router.include_router(merkle_router, prefix=prefix, tags=["Q7 Merkle Service"])
for prefix in ["/{email}/svc/q8/k/{attest_key}", "/svc/q8/k/{attest_key}", "/{email}/svc/q8", "/svc/q8"]:
    router.include_router(codebreak_router, prefix=prefix, tags=["Q8 Codebreaker Service"])
