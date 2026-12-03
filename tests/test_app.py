from fastapi.testclient import TestClient

from app import analyzer
from app.heuristics import analyze_offline
from app.main import app

client = TestClient(app)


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
