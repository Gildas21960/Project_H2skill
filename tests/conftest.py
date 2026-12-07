"""Shared test fixtures. Tests never call the real Gemini API."""

import json
from types import SimpleNamespace

import pytest

from app import analyzer, ratelimit


@pytest.fixture(autouse=True)
def _isolated(monkeypatch):
    """Fresh rate limits and caches, and no real API key, for every test."""
    ratelimit.reset()
    analyzer._cache.clear()
    analyzer._cooldown.clear()
    analyzer._clients.clear()
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_MODELS", raising=False)
    yield
    ratelimit.reset()


class FakeModels:
    """Stands in for `client.models`: returns queued responses or raises queued errors."""

    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.calls = []

    def generate_content(self, model, contents, config):
        self.calls.append({"model": model, "contents": contents, "config": config})
        out = self.outputs.pop(0) if self.outputs else {}
        if isinstance(out, Exception):
            raise out
        text = out if isinstance(out, str) else json.dumps(out)
        return SimpleNamespace(text=text)


@pytest.fixture
def fake_gemini(monkeypatch):
    """Install a fake Gemini client. Usage: models = fake_gemini([response_or_error, ...])."""

    def install(outputs):
        models = FakeModels(outputs)
        client = SimpleNamespace(models=models)
        monkeypatch.setattr(analyzer, "_client", lambda: client)
        return models

    return install


SCAM_VERDICT = {
    "risk_level": "dangerous",
    "risk_score": 96,
    "scam_type": "Bank impersonation",
    "summary": "This is a scam.",
    "red_flags": [{"signal": "Share the OTP", "explanation": "Banks never ask for it."}],
    "actions": ["Do not reply.", "Call your bank."],
    "transcript": "",
    "detected_language": "English",
}
