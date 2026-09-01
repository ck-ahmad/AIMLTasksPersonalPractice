"""
Full system entrypoint (Phases 0-7). Run with:
    uvicorn backend.main:app --reload

Serves the API at / and the static dashboard at /app (see frontend/).
"""

from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from backend.api import (
    projects, tech_stack, memory, decisions, requirements, tasks, bugs,
    timeline, conversations, conflicts, context, analytics, index_repo,
    search, export_import,
)

app = FastAPI(title="Local AI Context Optimization & Project Memory System")

app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

for router in (
    projects.router, tech_stack.router, memory.router, decisions.router,
    requirements.router, tasks.router, bugs.router, timeline.router,
    conversations.router, conflicts.router, context.router, analytics.router,
    index_repo.router, search.router, export_import.router,
):
    app.include_router(router)

_frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
if _frontend_dir.exists():
    app.mount("/app", StaticFiles(directory=str(_frontend_dir), html=True), name="frontend")


@app.get("/")
def root():
    return {
        "status": "ok",
        "phases_implemented": "0-7",
        "dashboard": "/app",
        "docs": "/docs",
    }
