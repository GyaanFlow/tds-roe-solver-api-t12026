"""Standalone console solver app for GA8. Deploy this separately for the console solver."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from T32026.GA8.console_page import router

app = FastAPI(title="GA8 Console Solver")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
