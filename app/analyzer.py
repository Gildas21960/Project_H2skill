"""Gemini-powered analysis with structured JSON output and offline fallback."""

import json
import logging
import os

from .heuristics import analyze_offline
from .prompts import RESPONSE_SCHEMA, SYSTEM_PROMPT, USER_TEMPLATE

log = logging.getLogger("scamshield")

MAX_TEXT_CHARS = 8000
LEVELS = {"safe", "suspicious", "dangerous"}


def _client():
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        return None
    from google import genai

    return genai.Client(api_key=key)


def _normalise(result: dict) -> dict:
    """Make the model output safe to render whatever it returned."""
    level = str(result.get("risk_level", "suspicious")).lower()
    if level not in LEVELS:
        level = "suspicious"
    try:
        score = int(result.get("risk_score", 50))
    except (TypeError, ValueError):
        score = 50
    score = max(0, min(100, score))
    flags = [
        {"signal": str(f.get("signal", ""))[:200], "explanation": str(f.get("explanation", ""))[:400]}
        for f in (result.get("red_flags") or [])
        if isinstance(f, dict)
    ][:5]
    actions = [str(a)[:300] for a in (result.get("actions") or [])][:4]
    return {
        "risk_level": level,
        "risk_score": score,
        "scam_type": str(result.get("scam_type", ""))[:120],
        "summary": str(result.get("summary", ""))[:600],
        "red_flags": flags,
        "actions": actions,
        "transcript": str(result.get("transcript", "") or "")[:4000],
        "detected_language": str(result.get("detected_language", ""))[:40],
    }


def analyze(
    text: str = "",
    language: str = "English",
    country: str = "unknown",
    image: tuple[bytes, str] | None = None,
    audio: tuple[bytes, str] | None = None,
) -> dict:
    text = (text or "")[:MAX_TEXT_CHARS]
    client = _client()
    if client is None:
        return analyze_offline(text)

    from google.genai import types

    parts = [
        types.Part.from_text(
            text=USER_TEMPLATE.format(
                language=language or "English",
                country=country or "unknown",
                content=text or "(no typed text — see attachment)",
            )
        )
    ]
    if image:
        parts.append(types.Part.from_bytes(data=image[0], mime_type=image[1]))
    if audio:
        parts.append(types.Part.from_bytes(data=audio[0], mime_type=audio[1]))

    try:
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-flash-latest"),
            contents=[types.Content(role="user", parts=parts)],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=RESPONSE_SCHEMA,
                temperature=0.2,
            ),
        )
        result = _normalise(json.loads(response.text))
        result["mode"] = "gemini"
        return result
    except Exception as exc:  # network, quota, bad JSON...
        log.warning("Gemini call failed, using offline mode: %s", exc)
        result = analyze_offline(text)
        result["mode"] = "offline"
        result["notice"] = "AI service unavailable, offline checker used."
        return result
