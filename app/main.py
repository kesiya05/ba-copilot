"""Web API and static pages."""
import os
import tempfile
import time
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel

from . import demo, llm, search, transcribe
from .checks import run_checks
from .export import to_markdown
from .store import Store

ROOT = Path(__file__).resolve().parent.parent
MAX_AUDIO = 25 * 1024 * 1024
app = FastAPI(title="AI Business Analyst Copilot")


def model_name() -> str:
    return os.getenv("MODEL", "demo")


def store() -> Store:
    return Store(os.getenv("DB_PATH", str(ROOT / "var" / "meetings.db")))


def build_spec(transcript: str, model: str):
    start = time.perf_counter()
    spec = demo.extract(transcript) if model == "demo" else llm.extract(transcript, model)
    spec.seconds = round(time.perf_counter() - start, 2)
    return run_checks(spec, transcript)


@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/api/info")
def info():
    return {"model": model_name()}


@app.get("/api/sample")
def sample():
    return {"title": "Clinic booking kickoff",
            "transcript": (ROOT / "data" / "meetings" / "clinic.txt").read_text()}


@app.post("/api/meetings")
def create(title: str = Form("Untitled meeting"), transcript: str = Form(""),
           audio: UploadFile | None = File(None)):
    try:
        if audio is not None and audio.filename:
            data = audio.file.read(MAX_AUDIO + 1)
            if len(data) > MAX_AUDIO:
                raise HTTPException(413, "Audio file is over 25 MB")
            with tempfile.NamedTemporaryFile(suffix=Path(audio.filename).suffix) as tmp:
                tmp.write(data)
                tmp.flush()
                transcript = transcribe.transcribe(tmp.name, os.getenv("WHISPER_SIZE", "base"))
        if not transcript.strip():
            raise HTTPException(422, "Paste a transcript or upload audio")
        if len(transcript) > 100_000:
            raise HTTPException(413, "Transcript is too long")
        spec = build_spec(transcript, model_name())
    except HTTPException:
        raise
    except Exception as exc:  # show a readable message in the page
        raise HTTPException(502, str(exc)[:300]) from exc
    meeting_id = store().save(title[:120], transcript, spec)
    return store().get(meeting_id)


@app.get("/api/meetings")
def meetings():
    return store().list()


@app.get("/api/meetings/{meeting_id}")
def meeting(meeting_id: int):
    found = store().get(meeting_id)
    if not found:
        raise HTTPException(404, "Meeting not found")
    return found


@app.get("/api/meetings/{meeting_id}/export.md", response_class=PlainTextResponse)
def export(meeting_id: int):
    found = meeting(meeting_id)
    return PlainTextResponse(
        to_markdown(found["title"], found["spec"]),
        headers={"Content-Disposition": f'attachment; filename="spec-{meeting_id}.md"'})


class Question(BaseModel):
    question: str


@app.post("/api/ask")
def ask(q: Question):
    db = store()
    docs = search.chunks([db.get(m["id"]) for m in db.list()])
    model = model_name()
    try:
        if model == "demo":
            hits = search.keyword_search(q.question, docs)
            text = "Closest passages from your meetings:" if hits else "I could not find that."
        else:
            hits = search.vector_search(q.question, docs)
            text = llm.answer(q.question, hits, model) if hits else "No meetings saved yet."
    except Exception as exc:
        raise HTTPException(502, str(exc)[:300]) from exc
    return {"answer": text, "sources": hits}
