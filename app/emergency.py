"""'I've already been scammed' guidance.

The steps are fixed, reviewed text. Gemini is only used to TRANSLATE them
(never to add advice), and translations are cached per language.
"""

import json
import logging
import os
import threading
from pathlib import Path

log = logging.getLogger("scamshield")

STEPS = [
    {"title": "Stop all contact now",
     "text": "Do not reply, do not send more money and do not share any more codes, even if they promise a refund."},
    {"title": "Call your bank or mobile-money provider immediately",
     "text": "Ask them to block your card or account and to stop or dispute the payment. The first hours matter most."},
    {"title": "Report the fraud",
     "text": "Use the official helpline below. In India, call 1930 as fast as possible: quick reports have a better chance of freezing the money."},
    {"title": "Secure your phone and accounts",
     "text": "Change your passwords and PINs. If they made you install an app like AnyDesk or TeamViewer, uninstall it."},
    {"title": "Keep the evidence",
     "text": "Save screenshots, phone numbers, links and transaction IDs. Do not delete the messages."},
    {"title": "Beware of 'recovery' offers",
     "text": "Anyone who asks for a fee to get your money back is also a scammer."},
    {"title": "Talk to someone you trust",
     "text": "It is not your fault. Scammers are professionals. Telling family also protects them."},
]

_cache: dict[str, list[dict]] = {"english": STEPS}
_lock = threading.Lock()

# Pre-translated steps (generated once with Gemini) so the emergency page is
# instant and doesn't depend on the AI service being available.
_I18N = Path(__file__).with_name("emergency_i18n.json")
if _I18N.exists():
    try:
        for _lang, _steps in json.loads(_I18N.read_text(encoding="utf-8")).items():
            if isinstance(_steps, list) and len(_steps) == len(STEPS):
                _cache[_lang] = _steps
    except (ValueError, OSError) as exc:
        log.warning("Could not load %s: %s", _I18N.name, exc)


def get_steps(language: str, client_factory, models: list[str]) -> tuple[list[dict], bool]:
    """Return (steps, translated). Falls back to English on any problem."""
    key = (language or "English").strip().lower()
    with _lock:
        if key in _cache:
            return _cache[key], key != "english"
    client = client_factory()
    if client is None:
        return STEPS, False

    from google.genai import types

    prompt = (
        f"Translate the JSON below into {language}. Use very simple words for a non-technical elderly reader. "
        "Keep the same structure and number of items. Translate only, do not add or remove advice. "
        "Keep numbers, app names and website names unchanged. "
        "Write correct, natural text in the language's own script, with all accents, apostrophes "
        "and punctuation (for example French: \"n'envoyez\", \"arrêtez\").\n\n" + json.dumps(STEPS, ensure_ascii=False)
    )
    schema = {
        "type": "ARRAY",
        "items": {
            "type": "OBJECT",
            "properties": {"title": {"type": "STRING"}, "text": {"type": "STRING"}},
            "required": ["title", "text"],
        },
    }
    for model in models:
        try:
            r = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json", response_schema=schema, temperature=0
                ),
            )
            steps = json.loads(r.text)
            if isinstance(steps, list) and len(steps) == len(STEPS):
                steps = [{"title": str(s["title"])[:200], "text": str(s["text"])[:500]} for s in steps]
                with _lock:
                    _cache[key] = steps
                return steps, True
        except Exception as exc:
            log.warning("Emergency translation with %s failed: %s", model, str(exc)[:200])
    return STEPS, False
