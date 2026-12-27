from __future__ import annotations

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

from T32026.GA8.dashboard import DASHBOARD_HTML
from T32026.GA8.main import router
from T32026.GA8.console_page import router as console_router

app = FastAPI(title="T3-2026 GA8 Helper Hub", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False,
                   allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["*"])
app.include_router(router)
app.include_router(console_router, prefix="/console", tags=["console"])


@app.middleware("http")
async def no_store(request: Request, call_next):
    try:
        response = await call_next(request)
    except Exception:
        response = JSONResponse(status_code=500, content={"error": "INTERNAL_ERROR"})
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def home():
    return HTMLResponse(DASHBOARD_HTML)


@app.options("/{path:path}", include_in_schema=False)
async def preflight(path: str):
    return Response(status_code=204)
