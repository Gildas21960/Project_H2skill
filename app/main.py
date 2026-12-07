"""ScamShield HTTP API and static web app."""

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

load_dotenv()

from . import ratelimit  # noqa: E402  (env must be loaded first)
from .analyzer import _client, _models, analyze, followup  # noqa: E402
from .config import (  # noqa: E402
    AUDIO_TYPES,
    IMAGE_TYPES,
    MAX_QUESTION_CHARS,
    MAX_UPLOAD_BYTES,
    safe_language,
)
from .emergency import get_steps  # noqa: E402
from .helplines import HELPLINES, get_helplines  # noqa: E402
from .security import SecurityHeadersMiddleware, looks_like_audio, looks_like_image  # noqa: E402

STATIC = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(title="ScamShield", version="1.2.0", docs_url=None, redoc_url=None)
app.add_middleware(GZipMiddleware, minimum_size=800)
app.add_middleware(SecurityHeadersMiddleware)


async def _read_upload(upload: UploadFile | None, allowed: set[str], kind: str) -> tuple[bytes, str] | None:
    """Read an uploaded file after checking its declared type, size and real signature."""
    if upload is None or not upload.filename:
        return None
    mime = (upload.content_type or "").split(";")[0].strip().lower()
    if mime not in allowed:
        raise HTTPException(415, f"Unsupported file type: {mime}")
    data = await upload.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File too large (max 8 MB)")
    checker = looks_like_image if kind == "image" else looks_like_audio
    if not checker(data):
        raise HTTPException(415, f"This file does not look like a valid {kind}.")
    return data, mime


def _enforce_rate_limit(request: Request) -> None:
    ip = ratelimit.client_ip(request.headers, request.client.host if request.client else "")
    message = ratelimit.check(ip)
    if message:
        raise HTTPException(429, message)


@app.get("/api/health")
def health() -> dict:
    """Liveness probe used by the host; also says whether the AI key is configured."""
    return {"status": "ok", "ai": bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))}


@app.get("/api/countries")
def countries() -> list[dict]:
    """Countries with verified reporting channels."""
    return [{"code": code, "name": info["name"]} for code, info in HELPLINES.items()]


@app.post("/api/analyze")
async def analyze_endpoint(
    request: Request,
    text: str = Form(""),
    language: str = Form("English"),
    country: str = Form("OTHER"),
    image: UploadFile | None = File(None),
    audio: UploadFile | None = File(None),
) -> dict:
    """Analyse a message (text, screenshot and/or voice) and return a scam verdict."""
    img = await _read_upload(image, IMAGE_TYPES, "image")
    aud = await _read_upload(audio, AUDIO_TYPES, "audio")
    if not text.strip() and not img and not aud:
        raise HTTPException(400, "Provide a message, a screenshot or a voice note.")
    _enforce_rate_limit(request)
    help_info = get_helplines(country)
    # The Gemini call is blocking I/O: run it in a worker thread so the server stays responsive.
    result = await run_in_threadpool(
        analyze, text=text, language=safe_language(language), country=help_info["name"], image=img, audio=aud
    )
    return {**result, "helplines": help_info}


class FollowUp(BaseModel):
    """A follow-up question about an analysed message."""

    question: str = Field(..., min_length=1, max_length=MAX_QUESTION_CHARS)
    context: dict = Field(default_factory=dict)
    history: list[dict] = Field(default_factory=list, max_length=20)
    language: str = "English"
    country: str = "OTHER"


@app.post("/api/followup")
def followup_endpoint(body: FollowUp, request: Request) -> dict:
    """Chat assistant: answer a question about the message that was just checked."""
    _enforce_rate_limit(request)
    help_info = get_helplines(body.country)
    helplines = "; ".join(f"{h['label']}: {h['value']}" for h in help_info["items"])
    return followup(body.question, body.context, body.history, safe_language(body.language), helplines)


@app.get("/api/emergency")
def emergency(language: str = "English", country: str = "OTHER") -> dict:
    """Step-by-step guidance for people who already paid or shared a code."""
    steps, translated = get_steps(safe_language(language), _client, _models())
    return {"steps": steps, "translated": translated, "helplines": get_helplines(country)}


# PWA files must be served from the site root to control the whole app.
@app.get("/manifest.webmanifest")
def manifest() -> FileResponse:
    return FileResponse(STATIC / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker() -> FileResponse:
    return FileResponse(STATIC / "sw.js", media_type="text/javascript", headers={"Cache-Control": "no-cache"})


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
