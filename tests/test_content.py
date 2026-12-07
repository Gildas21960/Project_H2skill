"""Content integrity: offline rules, helplines, emergency translations, front-end files."""

import json
import re
from pathlib import Path

import pytest

from app.config import LANGUAGES
from app.emergency import STEPS
from app.emergency import _cache as emergency_cache
from app.helplines import HELPLINES, get_helplines
from app.heuristics import analyze_offline

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("text", [
    "Share the OTP sent to your mobile immediately or your account will be blocked",
    "You are under digital arrest. Do not tell your family. Transfer Rs 50,000",
    "Congratulations, you won a lottery! Pay the processing fee now",
    "Install AnyDesk so our bank officer can help you",
    "Hi Mum, new number, send money urgently please",
])
def test_offline_rules_catch_common_scams(text):
    assert analyze_offline(text)["risk_level"] != "safe"


@pytest.mark.parametrize("text", [
    "Lunch at 1pm tomorrow?",
    "Your order has been delivered. Thank you for shopping with us.",
    "Happy birthday! Have a great day.",
])
def test_offline_rules_do_not_cry_wolf(text):
    assert analyze_offline(text)["risk_level"] == "safe"


def test_every_helpline_entry_is_well_formed():
    for code, info in HELPLINES.items():
        assert info["name"] and info["items"], code
        for item in info["items"]:
            assert item["label"] and item["value"]
            assert item["href"] == "" or re.match(r"^(https://|tel:|sms:|mailto:)", item["href"])


def test_unknown_country_gets_generic_advice():
    assert get_helplines("ZZ") == HELPLINES["OTHER"]
    assert get_helplines("in")["name"] == "India"


def test_emergency_translations_cover_all_languages_and_keep_key_facts():
    data = json.loads((ROOT / "app" / "emergency_i18n.json").read_text(encoding="utf-8"))
    assert {lang.lower() for lang in LANGUAGES} - {"english"} <= set(data)
    for lang, steps in data.items():
        assert len(steps) == len(STEPS), lang
        assert "1930" in steps[2]["text"], lang  # helpline number never translated away
        assert all(s["title"].strip() and s["text"].strip() for s in steps), lang
    assert "hindi" in emergency_cache  # loaded at import, no API call needed


def test_index_page_basics_for_accessibility():
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    assert '<html lang="en">' in html
    assert 'class="skip-link"' in html
    assert 'role="tablist"' in html and html.count('role="tabpanel"') == 3
    assert '<label for="text"' in html
    for img in re.findall(r"<img [^>]*>", html):
        assert "alt=" in img
    assert "<script>" not in html  # no inline scripts (strict CSP)


def test_manifest_is_valid_pwa():
    m = json.loads((ROOT / "static" / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert m["display"] == "standalone" and m["start_url"] == "/"
    assert any(i["sizes"] == "512x512" for i in m["icons"])


def test_emergency_translation_on_demand_and_fallback(monkeypatch):
    from types import SimpleNamespace

    from app import emergency

    translated = [{"title": f"T{i}", "text": f"X{i}"} for i in range(len(STEPS))]
    calls = []

    class Models:
        def generate_content(self, model, contents, config):
            calls.append(model)
            if model == "busy":
                raise RuntimeError("503")
            return SimpleNamespace(text=json.dumps(translated))

    monkeypatch.setattr(emergency, "_cache", {"english": STEPS})
    client = SimpleNamespace(models=Models())
    steps, ok = emergency.get_steps("Klingon", lambda: client, ["busy", "good"])
    assert ok and steps[0]["title"] == "T0" and calls == ["busy", "good"]
    assert emergency.get_steps("Klingon", lambda: client, ["good"]) == (steps, True)  # cached
    assert len(calls) == 2
    assert emergency.get_steps("Elvish", lambda: None, ["good"]) == (STEPS, False)  # offline -> English
