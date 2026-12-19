from __future__ import annotations

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

from T32026.GA7.dashboard import DASHBOARD_HTML
from T32026.GA7.main import router

app = FastAPI(title="T3-2026 GA7 Helper Hub", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False,
                   allow_methods=["GET", "OPTIONS"], allow_headers=["*"])
app.include_router(router)


@app.middleware("http")
async def no_store(request: Request, call_next):
    """Answers depend on the email: never let a proxy cache one student's response for another."""
    try:
        response = await call_next(request)
    except Exception:  # never leak a traceback; the grader/page only needs to know it failed
        response = JSONResponse(status_code=500, content={"error": "INTERNAL_ERROR"})
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def home():
    return HTMLResponse(DASHBOARD_HTML)


@app.options("/{path:path}", include_in_schema=False)
async def preflight(path: str):
    return Response(status_code=204)
