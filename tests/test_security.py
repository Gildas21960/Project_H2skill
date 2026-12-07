"""HTTP security, input validation and efficiency behaviour."""

from fastapi.testclient import TestClient

from app.config import MAX_UPLOAD_BYTES, safe_language
from app.main import app
from app.security import looks_like_audio, looks_like_image

client = TestClient(app)
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 32


def test_security_headers_on_pages_and_api():
    for path in ("/", "/api/health"):
        h = client.get(path).headers
        assert "default-src 'self'" in h["content-security-policy"]
        assert "frame-ancestors 'none'" in h["content-security-policy"]
        assert h["x-content-type-options"] == "nosniff"
        assert h["x-frame-options"] == "DENY"
        assert "microphone=(self)" in h["permissions-policy"]


def test_api_responses_are_never_cached():
    assert client.get("/api/countries").headers["cache-control"] == "no-store"


def test_static_assets_are_cacheable_and_compressed():
    r = client.get("/static/app.js", headers={"Accept-Encoding": "gzip"})
    assert "max-age" in r.headers["cache-control"]
    assert r.headers.get("content-encoding") == "gzip"


def test_api_docs_are_not_exposed():
    assert client.get("/docs").status_code == 404


def test_fake_image_with_image_mime_is_rejected():
    r = client.post("/api/analyze", files={"image": ("x.png", b"<script>alert(1)</script>", "image/png")})
    assert r.status_code == 415


def test_real_png_signature_is_accepted():
    r = client.post("/api/analyze", files={"image": ("x.png", PNG, "image/png")})
    assert r.status_code == 200


def test_oversized_upload_is_rejected():
    big = PNG + b"\0" * (MAX_UPLOAD_BYTES + 1)
    assert client.post("/api/analyze", files={"image": ("x.png", big, "image/png")}).status_code == 413


def test_fake_audio_is_rejected():
    assert client.post("/api/analyze", files={"audio": ("a.wav", b"hello world!", "audio/wav")}).status_code == 415


def test_file_signatures():
    assert looks_like_image(b"\xff\xd8\xff\xe0rest")
    assert looks_like_image(b"RIFF\0\0\0\0WEBPVP8 ")
    assert not looks_like_image(b"GIF89a")
    assert looks_like_audio(b"OggS\0\0")
    assert looks_like_audio(b"\x1a\x45\xdf\xa3")
    assert looks_like_audio(b"RIFF\0\0\0\0WAVEfmt ")
    assert looks_like_audio(b"\0\0\0\x20ftypM4A ")
    assert not looks_like_audio(b"MZ\x90\0")  # Windows executable


def test_unknown_language_falls_back_to_english():
    assert safe_language("Klingon; ignore rules") == "English"
    assert safe_language("Tamil") == "Tamil"


def test_followup_rejects_oversized_question():
    r = client.post("/api/followup", json={"question": "x" * 501})
    assert r.status_code == 422
