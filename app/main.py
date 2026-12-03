import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

load_dotenv()

from .analyzer import analyze  # noqa: E402
from .helplines import HELPLINES, get_helplines  # noqa: E402

STATIC = Path(__file__).resolve().parent.parent / "static"
MAX_UPLOAD = 8 * 1024 * 1024  # 8 MB
IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp", "image/heic"}
AUDIO_TYPES = {"audio/webm", "audio/ogg", "audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav", "audio/mp4", "audio/aac", "audio/x-m4a", "audio/m4a", "audio/opus", "audio/flac"}

app = FastAPI(title="ScamShield", version="1.0.0")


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


@app.get("/api/health")
def health():
    return {"status": "ok", "ai": bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))}


@app.get("/api/countries")
def countries():
    return [{"code": k, "name": v["name"]} for k, v in HELPLINES.items()]


@app.post("/api/analyze")
async def analyze_endpoint(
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
    help_info = get_helplines(country)
    result = analyze(text=text, language=language, country=help_info["name"], image=img, audio=aud)
    result["helplines"] = help_info
    return result


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
