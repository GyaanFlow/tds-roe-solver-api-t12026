from __future__ import annotations

import re
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from T32026.GA7 import solvers

router = APIRouter()
EMAIL_RE = re.compile(r"[^\s@/]+@[^\s@/]+\.[^\s@/]+")
# served files per question: name -> key in the solver result
FILES = {
    "q2": {"worker.js": "worker_js", "wrangler.jsonc": "wrangler_jsonc"},
    "q3": {"index.html": "index_html"},
    "q4": {"index.html": "index_html", "app.py": "app_py", "requirements.txt": "requirements_txt"},
    "q7": {"worker.js": "worker_js", "wrangler.jsonc": "wrangler_jsonc"},
    # Q7 as a Hugging Face Docker Space (the exam also accepts an hf.space URL)
    "q7hf": {"app.py": "hf_app_py", "Dockerfile": "hf_dockerfile", "requirements.txt": "hf_requirements_txt",
             "README.md": "hf_readme_md"},
}
# questions whose single pasteable answer is in result["answer"]
PASTE = {"q1", "q6", "q8", "q9", "q10", "q11"}


def _email(request: Request, email: str | None = None) -> str:
    return str(email or request.scope.get("tenant_email") or request.query_params.get("email") or "").strip().lower()


def _bad_email(email: str) -> JSONResponse | None:
    if not email or len(email) > 254 or not EMAIL_RE.fullmatch(email):
        return JSONResponse(status_code=400, content={"error": "VALID_EMAIL_REQUIRED"})
    return None


def _version(request: Request) -> str:
    """The exam seeds with a ``version`` suffix (empty today). Allow ``?version=`` so a re-issued exam still works."""
    return request.query_params.get("version", "")[:64]


def _solve(qid: str, email: str, version: str = "") -> dict[str, Any]:
    exam_id, fn = solvers.QUESTIONS[qid]
    return {"question": qid, "id": exam_id, **fn(email, version)}


@router.get("/health")
async def health():
    return {"status": "ok", "service": "t3ga7", "questions": list(solvers.QUESTIONS)}


@router.get("/{email}/answers")
@router.get("/answers", include_in_schema=False)
async def all_answers(request: Request, email: str | None = None):
    student = _email(request, email)
    if (bad := _bad_email(student)):
        return bad
    out = {}
    for qid in solvers.QUESTIONS:
        r = _solve(qid, student, _version(request))
        # keep the index light: pasteable answers in full, deployable questions only their identifying values
        out[qid] = {"id": r["id"], "answer": r["answer"]} if qid in PASTE else {
            k: v for k, v in r.items() if k not in ("worker_js", "app_py", "index_html", "wrangler_jsonc", "requirements_txt")}
    return out


@router.get("/{email}/answers/{qid}")
@router.get("/answers/{qid}", include_in_schema=False)
async def answer(request: Request, qid: str, email: str | None = None):
    student = _email(request, email)
    if (bad := _bad_email(student)):
        return bad
    qid = qid.lower().removesuffix(".txt")
    if qid not in solvers.QUESTIONS:
        return JSONResponse(status_code=404, content={"error": "UNKNOWN_QUESTION", "valid": list(solvers.QUESTIONS)})
    result = _solve(qid, student, _version(request))
    if request.url.path.endswith(".txt") and "answer" in result:
        return PlainTextResponse(str(result["answer"]))
    return result


@router.get("/{email}/files/{qid}/{name}")
@router.get("/files/{qid}/{name}", include_in_schema=False)
async def file(request: Request, qid: str, name: str, email: str | None = None):
    student = _email(request, email)
    if (bad := _bad_email(student)):
        return bad
    qid = qid.lower()
    key = FILES.get(qid, {}).get(name)
    if not key:
        return JSONResponse(status_code=404, content={"error": "NO_SUCH_FILE", "files": FILES})
    base = "q7" if qid == "q7hf" else qid
    return PlainTextResponse(_solve(base, student, _version(request))[key])
