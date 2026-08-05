"""FastAPI app for the Office Agent MCP Assistant demo."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from office_agents.agents import OfficeWorkflowOrchestrator


ROOT = Path(__file__).resolve().parents[1]
STATIC_DIR = ROOT / "app" / "static"
SAMPLE_NOTES = ROOT / "data" / "sample_meeting_notes.txt"

app = FastAPI(title="Office Agent MCP Assistant")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class MeetingRequest(BaseModel):
    notes: str


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/sample")
def sample_notes() -> dict[str, str]:
    return {"notes": SAMPLE_NOTES.read_text(encoding="utf-8")}


@app.post("/api/analyze")
def analyze_meeting(request: MeetingRequest) -> dict:
    orchestrator = OfficeWorkflowOrchestrator()
    result = orchestrator.run(request.notes)
    return asdict(result)
