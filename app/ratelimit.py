"""Small in-memory rate limiter (one server instance, no extra service needed).

- Per visitor (IP): a burst limit per minute and a daily limit, so one
  person or bot can't drain the free Gemini quota.
- Global daily AI budget: past it, the app keeps answering with the
  offline checker instead of failing.
"""

import os
import threading
import time
from collections import defaultdict, deque

PER_MINUTE = int(os.getenv("RATE_PER_MINUTE", "8"))
PER_DAY = int(os.getenv("RATE_PER_DAY", "80"))
GLOBAL_AI_PER_DAY = int(os.getenv("GLOBAL_AI_PER_DAY", "1200"))

_lock = threading.Lock()
_hits: dict[str, deque] = defaultdict(deque)
_global = {"day": "", "count": 0}


def client_ip(headers, fallback: str) -> str:
    # Render (and most hosts) put the real visitor IP first in X-Forwarded-For.
    fwd = headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() or fallback or "unknown"


def check(ip: str, now: float | None = None) -> str | None:
    """Return an error message if this visitor must wait, else None (and record the hit)."""
    now = now or time.time()
    with _lock:
        q = _hits[ip]
        while q and q[0] < now - 86400:
            q.popleft()
        last_minute = sum(1 for t in q if t > now - 60)
        if last_minute >= PER_MINUTE:
            return "Too many checks in a minute. Please wait a moment and try again."
        if len(q) >= PER_DAY:
            return "Daily limit reached for this device. Please come back tomorrow."
        q.append(now)
        if len(_hits) > 50_000:  # keep memory bounded
            _hits.clear()
        return None


def ai_budget_available(now: float | None = None) -> bool:
    """Count one AI call against the global daily budget."""
    day = time.strftime("%Y-%m-%d", time.gmtime(now or time.time()))
    with _lock:
        if _global["day"] != day:
            _global.update(day=day, count=0)
        if _global["count"] >= GLOBAL_AI_PER_DAY:
            return False
        _global["count"] += 1
        return True


def reset():
    with _lock:
        _hits.clear()
        _global.update(day="", count=0)
