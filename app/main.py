import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

load_dotenv()

from . import ratelimit  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from .analyzer import _client, _models, analyze, followup  # noqa: E402
from .emergency import get_steps  # noqa: E402
from .helplines import HELPLINES, get_helplines  # noqa: E402

STATIC = Path(__file__).resolve().parent.parent / "static"
MAX_UPLOAD = 8 * 1024 * 1024  # 8 MB
IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp", "image/heic"}
AUDIO_TYPES = {"audio/webm", "audio/ogg", "audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav", "audio/mp4", "audio/aac", "audio/x-m4a", "audio/m4a", "audio/opus", "audio/flac"}

LANGUAGES = {
    "English", "Hindi", "Bengali", "Tamil", "Telugu", "Marathi", "Gujarati", "Kannada", "Malayalam", "Punjabi",
    "Urdu", "French", "Spanish", "Portuguese", "Arabic", "Swahili", "Yoruba", "Hausa", "Indonesian", "Chinese",
}

app = FastAPI(title="ScamShield", version="1.1.0")


async def _read(upload: UploadFile | None, allowed: set[str]) -> tuple[bytes, str] | None:
    if upload is None or not upload.filename:
        return None
    mime = (upload.content_type or "").split(";")[0]
    if mime not in allowed:
        raise HTTPException(415, f"Unsupported file type: {mime}")
    data = await upload.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "File too large (max 8 MB)")
    return data, mime


def _limit(request: Request):
    ip = ratelimit.client_ip(request.headers, request.client.host if request.client else "")
    msg = ratelimit.check(ip)
    if msg:
        raise HTTPException(429, msg)


@app.get("/api/health")
def health():
    return {"status": "ok", "ai": bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))}


@app.get("/api/countries")
def countries():
    return [{"code": k, "name": v["name"]} for k, v in HELPLINES.items()]


@app.post("/api/analyze")
async def analyze_endpoint(
    request: Request,
    text: str = Form(""),
    language: str = Form("English"),
    country: str = Form("OTHER"),
    image: UploadFile | None = File(None),
    audio: UploadFile | None = File(None),
):
    img = await _read(image, IMAGE_TYPES)
    aud = await _read(audio, AUDIO_TYPES)
    if not text.strip() and not img and not aud:
        raise HTTPException(400, "Provide a message, a screenshot or a voice note.")
    _limit(request)
    help_info = get_helplines(country)
    result = analyze(text=text, language=language, country=help_info["name"], image=img, audio=aud)
    result["helplines"] = help_info
    return result


class FollowUp(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    context: dict = {}
    history: list[dict] = []
    language: str = "English"
    country: str = "OTHER"


@app.post("/api/followup")
def followup_endpoint(body: FollowUp, request: Request):
    _limit(request)
    language = body.language if body.language in LANGUAGES else "English"
    help_info = get_helplines(body.country)
    helplines = "; ".join(f"{h['label']}: {h['value']}" for h in help_info["items"])
    return followup(body.question, body.context or {}, body.history or [], language, helplines)


@app.get("/api/emergency")
def emergency(request: Request, language: str = "English", country: str = "OTHER"):
    if language not in LANGUAGES:
        language = "English"
    steps, translated = get_steps(language, _client, _models())
    return {"steps": steps, "translated": translated, "helplines": get_helplines(country)}


# PWA files must be served from the site root to control the whole app.
@app.get("/manifest.webmanifest")
def manifest():
    return FileResponse(STATIC / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker():
    return FileResponse(STATIC / "sw.js", media_type="text/javascript", headers={"Cache-Control": "no-cache"})


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
