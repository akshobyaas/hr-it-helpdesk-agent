"""FastAPI app: text chat + voice endpoints and the web UI.

Run:  uvicorn helpdesk.api.main:app --port 8000     then open http://localhost:8000
"""
from __future__ import annotations

import asyncio
import base64
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from helpdesk.agent.graph import ask, build_graph
from helpdesk.config import settings
from helpdesk.voice.speech import synthesize, transcribe

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("helpdesk")
STATIC = Path(__file__).parent / "static"
MAX_AUDIO_BYTES = 5 * 1024 * 1024  # ~2.5 min of 16 kHz mono WAV


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.graph = await build_graph()
    log.info("Agent graph ready")
    yield


app = FastAPI(title="Northwind HR/IT Helpdesk Agent", lifespan=lifespan)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(default="web", max_length=64)


@app.get("/")
async def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
async def health():
    return {"ok": True}


async def _ask(message: str, session_id: str) -> dict:
    try:
        return await ask(app.state.graph, message, session_id)
    except Exception as exc:  # e.g. invalid API key, quota exceeded, model renamed
        log.exception("Agent failed")
        raise HTTPException(502, f"The assistant is unavailable right now ({type(exc).__name__}).") from exc


@app.post("/api/chat")
async def chat(req: ChatRequest):
    return await _ask(req.message, req.session_id)


@app.post("/api/voice")
async def voice(audio: UploadFile = File(...), session_id: str = Form("web-voice")):
    data = await audio.read()
    if not data or len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(400, "Audio missing or too long.")

    try:
        transcript = await asyncio.to_thread(transcribe, data, audio.content_type or "audio/wav")
    except Exception as exc:
        log.exception("Transcription failed")
        raise HTTPException(502, f"Couldn't transcribe the audio right now ({type(exc).__name__}). Try again or type the question.") from exc
    if not transcript:
        return {"transcript": "", "answer": "Sorry, I didn't catch that. Could you say it again?",
                "sources": [], "tool_calls": [], "guard": {}, "audio_b64": None}

    # Same graph, same guardrails as typed chat.
    result = await _ask(transcript, session_id)

    audio_b64, tts_error = None, None
    try:
        if not settings.tts_model:
            raise RuntimeError("no TTS_MODEL configured; browser voice used")
        wav = await asyncio.to_thread(synthesize, result["answer"])
        audio_b64 = base64.b64encode(wav).decode()
    except Exception as exc:  # UI falls back to the browser's speech synthesis
        log.warning("TTS failed: %s", exc)
        tts_error = str(exc)[:200]
    return {"transcript": transcript, **result, "audio_b64": audio_b64, "tts_error": tts_error}
