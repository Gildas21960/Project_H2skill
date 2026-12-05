import pytest
from fastapi.testclient import TestClient

from app import analyzer, ratelimit
from app.heuristics import analyze_offline
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def _fresh_limits(monkeypatch):
    ratelimit.reset()
    # Tests never call the real Gemini API.
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    yield
    ratelimit.reset()


def test_rate_limit_per_minute():
    for _ in range(ratelimit.PER_MINUTE):
        assert ratelimit.check("1.2.3.4", now=1000) is None
    assert ratelimit.check("1.2.3.4", now=1000) is not None
    assert ratelimit.check("5.6.7.8", now=1000) is None  # other visitors unaffected
    assert ratelimit.check("1.2.3.4", now=1061) is None  # a minute later it's fine


def test_api_returns_429_when_limited():
    for _ in range(ratelimit.PER_MINUTE):
        assert client.post("/api/analyze", data={"text": "hello"}).status_code == 200
    r = client.post("/api/analyze", data={"text": "hello"})
    assert r.status_code == 429
    assert "wait" in r.json()["detail"]


def test_forwarded_ip_is_used():
    assert ratelimit.client_ip({"x-forwarded-for": "9.9.9.9, 10.0.0.1"}, "10.0.0.1") == "9.9.9.9"


def test_global_ai_budget():
    ratelimit._global.update(day="", count=0)
    for _ in range(ratelimit.GLOBAL_AI_PER_DAY):
        assert ratelimit.ai_budget_available(now=0)
    assert not ratelimit.ai_budget_available(now=0)


def test_emergency_steps_offline():
    r = client.get("/api/emergency", params={"language": "NotALanguage", "country": "IN"})
    body = r.json()
    assert r.status_code == 200
    assert len(body["steps"]) == 7
    assert body["helplines"]["name"] == "India"


def test_pwa_files_served():
    m = client.get("/manifest.webmanifest")
    assert m.status_code == 200 and m.json()["share_target"]["params"]["text"] == "text"
    assert client.get("/sw.js").status_code == 200
    assert client.get("/static/icons/icon-192.png").status_code == 200


def test_offline_flags_bank_scam():
    r = analyze_offline("Your account is BLOCKED due to KYC. Share the OTP immediately: bit.ly/x")
    assert r["risk_level"] == "dangerous"
    assert r["red_flags"]


def test_offline_flags_all_examples():
    examples = [
        "This is officer Sharma from CBI Mumbai. A parcel in your name contains illegal drugs. You are under digital arrest. Do not tell your family. Transfer Rs 95,000 for verification or police will reach your home in 2 hours.",
        "Dear Customer, your SBI account will be BLOCKED today due to pending KYC. Update immediately: http://sbi-kyc-update.xyz/verify and share the OTP sent to your mobile to avoid suspension.",
        "Congratulations! You are selected for a part-time job. Like YouTube videos and earn Rs 3000 daily. Contact HR on Telegram @easyjobs_hr. Small registration fee of Rs 499 required.",
        "Hi Mum, this is my new number, my phone broke. I need to pay a bill urgently, can you send money to this account? I'll pay you back tomorrow",
    ]
    for text in examples:
        assert analyze_offline(text)["risk_level"] != "safe", text
    assert analyze_offline(examples[0])["risk_level"] == "dangerous"


def test_offline_normal_message_is_safe():
    r = analyze_offline("See you at the team meeting at 3pm tomorrow.")
    assert r["risk_level"] == "safe"


def test_normalise_clamps_bad_model_output():
    r = analyzer._normalise({"risk_level": "EVIL", "risk_score": 900, "red_flags": ["x", {"signal": "a"}]})
    assert r["risk_level"] == "suspicious"
    assert r["risk_score"] == 100
    assert r["red_flags"] == [{"signal": "a", "explanation": ""}]


def test_api_requires_input():
    assert client.post("/api/analyze", data={"text": "  "}).status_code == 400


def test_api_rejects_wrong_file_type():
    r = client.post("/api/analyze", files={"image": ("a.txt", b"hello", "text/plain")})
    assert r.status_code == 415


def test_api_offline_roundtrip(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    r = client.post("/api/analyze", data={"text": "You won a lottery! Send gift card codes now", "country": "IN"})
    body = r.json()
    assert r.status_code == 200
    assert body["mode"] == "offline"
    assert body["helplines"]["name"] == "India"


def test_index_served():
    assert "ScamShield" in client.get("/").text


def test_followup_offline_and_validation():
    r = client.post("/api/followup", json={"question": "Am I safe?", "context": {"risk_level": "dangerous"}})
    assert r.status_code == 200 and r.json()["mode"] == "offline"
    assert client.post("/api/followup", json={"question": ""}).status_code == 422
