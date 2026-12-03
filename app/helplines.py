"""Curated, verified reporting channels.

Kept as static data on purpose: the model is never allowed to invent
helpline numbers. Add a country only with an official source.
"""

HELPLINES = {
    "IN": {
        "name": "India",
        "items": [
            {"label": "National Cyber Crime Helpline", "value": "1930", "href": "tel:1930"},
            {"label": "Report online", "value": "cybercrime.gov.in", "href": "https://cybercrime.gov.in"},
            {"label": "Report fraud calls/SMS (Chakshu)", "value": "sancharsaathi.gov.in", "href": "https://sancharsaathi.gov.in"},
        ],
    },
    "US": {
        "name": "United States",
        "items": [
            {"label": "FTC fraud report", "value": "reportfraud.ftc.gov", "href": "https://reportfraud.ftc.gov"},
            {"label": "Forward scam texts to", "value": "7726 (SPAM)", "href": "sms:7726"},
        ],
    },
    "GB": {
        "name": "United Kingdom",
        "items": [
            {"label": "Forward scam texts to", "value": "7726", "href": "sms:7726"},
            {"label": "Scam emails", "value": "report@phishing.gov.uk", "href": "mailto:report@phishing.gov.uk"},
        ],
    },
    "CA": {
        "name": "Canada",
        "items": [
            {"label": "Canadian Anti-Fraud Centre", "value": "1-888-495-8501", "href": "tel:18884958501"},
        ],
    },
    "AU": {
        "name": "Australia",
        "items": [
            {"label": "Scamwatch", "value": "scamwatch.gov.au", "href": "https://www.scamwatch.gov.au"},
        ],
    },
    "OTHER": {
        "name": "Other countries",
        "items": [
            {"label": "Call your bank / mobile-money provider", "value": "Use the number on your card or official app", "href": ""},
            {"label": "Report to local police", "value": "Keep screenshots as evidence", "href": ""},
        ],
    },
}


def get_helplines(country: str) -> dict:
    return HELPLINES.get((country or "").upper(), HELPLINES["OTHER"])
