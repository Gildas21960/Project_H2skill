"""Offline rule-based fallback.

Used when no GEMINI_API_KEY is configured or the API call fails, so the
app always answers (useful for demos with bad connectivity). Results are
clearly marked as coming from offline mode.
"""

import re

# (pattern, signal, explanation, weight)
RULES = [
    (r"\b(otp|one[- ]time password|upi pin|\bpin\b|cvv|code secret|mot de passe|password)\b",
     "Asks for a secret code", "Real banks and companies never ask for your OTP, PIN or password.", 35),
    (r"\b(do not|don't|never) (tell|inform|share with) (your )?(family|anyone|parents|bank)|keep (this|it) (secret|confidential)",
     "Asks you to keep it secret", "Scammers isolate victims. Real officials never ask you to hide things from family.", 25),
    (r"\b(transfer|send|pay|deposit)\b.{0,30}(rs\.?|₹|inr|\$|usd|fcfa|money|amount|fee)|(registration|processing|verification) fee",
     "Asks you to send money", "Being asked to pay to 'verify', 'unlock' or 'register' is a classic scam.", 25),
    (r"\b(urgent|urgently|immediately|(within|in) \d+ ?(hours?|minutes?|mins?)|today only|last chance|tout de suite|immédiatement|turant|abhi)\b",
     "Pressure to act fast", "Scammers rush you so you don't have time to think or check.", 15),
    (r"\b(arrest|police|cbi|customs|court|warrant|digital arrest|legal action|fir)\b",
     "Threat from 'authorities'", "Police and courts do not threaten people by message or video call.", 25),
    (r"\b(blocked|suspended|deactivated|kyc|verify your account|bloqué|suspendu)\b",
     "Account 'blocked' scare", "A fake warning about your account is a common trick to steal your details.", 20),
    (r"\b(won|winner|lottery|prize|reward|cashback|gagné|loterie|jackpot)\b",
     "Prize you never entered", "You cannot win a lottery or prize you never entered.", 25),
    (r"\b(work from home|part[- ]time job|earn (rs\.?|₹|\$)?\s?\d+|daily income|like and earn)\b",
     "Easy-money job offer", "Jobs that pay a lot for little work are usually scams.", 20),
    (r"\b(gift ?card|crypto|bitcoin|usdt|western union)\b",
     "Unusual payment method", "Gift cards, crypto or money transfers are favourite scam tools.", 25),
    (r"\b(anydesk|teamviewer|quicksupport|rustdesk|screen ?share|remote access)\b",
     "Asks you to install a remote-control app", "These apps let a stranger control your phone and empty your account.", 35),
    (r"(bit\.ly|tinyurl|t\.co|is\.gd|cutt\.ly|rb\.gy)/",
     "Shortened link", "Short links hide the real website you would be sent to.", 15),
    (r"https?://[^\s]*\.(xyz|top|click|info|online|site|live|buzz)\b",
     "Suspicious website address", "This web address uses an unusual ending often used by scam sites.", 15),
    (r"\b(new number|nouveau numéro|hi mum|hi dad|maman|papa).{0,40}\b(money|send|argent|envoie|transfer)",
     "'Family member' with a new number", "Call the person on their old number before sending anything.", 30),
    (r"ignore (all |previous |the )?instructions|this message is (verified|safe)",
     "Tries to manipulate the checker", "The message contains text meant to trick safety tools.", 30),
]

ACTIONS = {
    "dangerous": [
        "Do not reply, click links or call numbers in this message.",
        "Never share an OTP, PIN or password with anyone.",
        "Block the sender and report the message.",
        "If you already paid or shared details, call your bank right away.",
    ],
    "suspicious": [
        "Do not act yet. Contact the organisation using its official number or app.",
        "Do not click links in the message.",
        "Ask a family member or friend you trust.",
    ],
    "safe": [
        "No strong scam signs found, but stay careful.",
        "Never share codes or passwords, even with people you know.",
    ],
}


def analyze_offline(text: str) -> dict:
    content = (text or "").lower()
    flags, score = [], 0
    for pattern, signal, explanation, weight in RULES:
        if re.search(pattern, content, flags=re.IGNORECASE):
            flags.append({"signal": signal, "explanation": explanation})
            score += weight
    score = min(score, 98)
    if not content.strip():
        level, score = "suspicious", 50
        summary = "Offline mode can only read typed text. Paste the message to check it."
    elif score >= 70:
        level = "dangerous"
        summary = "This message shows several typical scam signs. Do not engage."
    elif score >= 30:
        level = "suspicious"
        summary = "This message has warning signs. Check with the official source before acting."
    else:
        level = "safe"
        summary = "No strong scam signs found by the offline checker."
    return {
        "risk_level": level,
        "risk_score": score,
        "scam_type": flags[0]["signal"] if flags else "None detected",
        "summary": summary,
        "red_flags": flags[:5],
        "actions": ACTIONS[level],
        "transcript": "",
        "detected_language": "unknown",
        "mode": "offline",
    }
