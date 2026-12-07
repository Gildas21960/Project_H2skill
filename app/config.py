"""Central configuration and constants (one place to read and change limits)."""

MAX_UPLOAD_BYTES = 8 * 1024 * 1024  # 8 MB per file
MAX_TEXT_CHARS = 8000
MAX_QUESTION_CHARS = 500

LANGUAGES = frozenset({
    "English", "Hindi", "Bengali", "Tamil", "Telugu", "Marathi", "Gujarati", "Kannada", "Malayalam", "Punjabi",
    "Urdu", "French", "Spanish", "Portuguese", "Arabic", "Swahili", "Yoruba", "Hausa", "Indonesian", "Chinese",
})
DEFAULT_LANGUAGE = "English"

IMAGE_TYPES = frozenset({"image/png", "image/jpeg", "image/webp", "image/heic"})
AUDIO_TYPES = frozenset({
    "audio/webm", "audio/ogg", "audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav", "audio/mp4",
    "audio/aac", "audio/x-m4a", "audio/m4a", "audio/opus", "audio/flac",
})


def safe_language(language: str | None) -> str:
    """Only accept the languages offered in the UI (prevents prompt stuffing via this field)."""
    return language if language in LANGUAGES else DEFAULT_LANGUAGE
