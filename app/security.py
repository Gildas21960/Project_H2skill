"""HTTP hardening: security headers, cache policy and upload content checks."""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",  # dynamic width of the risk meter
    "img-src 'self' data: blob:",
    "media-src 'self' blob:",
    "connect-src 'self'",
    "manifest-src 'self'",
    "worker-src 'self'",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "object-src 'none'",
])

SECURITY_HEADERS = {
    "Content-Security-Policy": CSP,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "microphone=(self), camera=(), geolocation=(), payment=()",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Cross-Origin-Opener-Policy": "same-origin",
}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adds security headers to every response and sets a sensible cache policy."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        path = request.url.path
        if path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"  # verdicts are personal
        elif path.startswith("/static/"):
            # Assets are versioned (?v=N) in index.html, so they can be cached for a week.
            response.headers["Cache-Control"] = "public, max-age=604800"
        else:
            response.headers.setdefault("Cache-Control", "no-cache")
        return response


def _is_iso_media(data: bytes) -> bool:
    return data[4:8] == b"ftyp"  # MP4 / M4A / HEIC family


def looks_like_image(data: bytes) -> bool:
    """Check the real file signature, not just the declared MIME type."""
    return (
        data.startswith(b"\x89PNG\r\n\x1a\n")
        or data.startswith(b"\xff\xd8\xff")
        or (data.startswith(b"RIFF") and data[8:12] == b"WEBP")
        or _is_iso_media(data)
    )


def looks_like_audio(data: bytes) -> bool:
    """Accept the containers browsers and phones actually produce."""
    return (
        data.startswith(b"\x1a\x45\xdf\xa3")  # WebM / Matroska (Chrome, Firefox recorder)
        or data.startswith(b"OggS")  # Ogg / Opus (WhatsApp voice notes)
        or (data.startswith(b"RIFF") and data[8:12] == b"WAVE")
        or data.startswith(b"ID3")  # MP3 with tags
        or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"\xff\xf1", b"\xff\xf9")  # MP3 / AAC frames
        or data.startswith(b"fLaC")
        or _is_iso_media(data)  # M4A / MP4 (Safari recorder, iPhone)
    )
