#!/usr/bin/env python3
"""Hard spending stop for the owner's monthly Claude API credits.

Owner, 19 Dec 2026 01:03: "stay under $99.50 worth... it resets on 6th of every month".
Every job that calls the Claude API runs `python3 tools/apispend.py check LOG...` first and skips its call if this
exits non-zero. LOG files are the jobs' usage logs (one JSON line per call with t, input_tokens, output_tokens):
feed-data:triage-usage.jsonl, fb-queue:usage.jsonl and gap-data:gap-usage.jsonl. Spend is also paced: each UTC day may use only an even
share of what is left until the next reset on the 6th (owner, 19 Dec 2026 01:10: "plan that out"). Prices: Claude Haiku 5.5, platform.claude.com pricing,
19 Dec 2026 (USD per million tokens; prompts over 100k tokens cost five times as much).
"""
import json, sys, datetime as dt

CAP = 99.50          # owner's limit for one credit month
HEADROOM = 0.75      # stop this far below the cap: covers the next call and rounding
MARGIN = 1.10        # count every call 10% dearer than list price, to be safe
PRICE = {"small": (0.10, 0.50), "big": (0.50, 2.50)}   # (input, output) per million tokens


def month_start(now):
    """Credits reset on the 6th of each month (taken as 00:00 UTC)."""
    y, m = now.year, now.month
    if now.day < 6:
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return dt.datetime(y, m, 6, tzinfo=dt.timezone.utc)


SONNET = {"in": 2.0, "out": 10.0, "write": 2.5, "read": 0.10, "search": 0.01}   # Sonnet 5.6, platform.claude.com, 2 Jan 2027


def cost(u):
    if "sonnet" in str(u.get("model", "")):
        g = lambda k: u.get(k) or 0
        tok = g("input_tokens") * SONNET["in"] + g("output_tokens") * SONNET["out"] + g("cache_write") * SONNET["write"] + g("cache_read") * SONNET["read"]
        return (tok / 1e6 + g("searches") * SONNET["search"]) * MARGIN
    i, o = u.get("input_tokens") or 0, u.get("output_tokens") or 0
    pi, po = PRICE["big" if i > 100_000 else "small"]
    return (i * pi + o * po) / 1e6 * MARGIN


def spent(paths, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    start = month_start(now)
    total = 0.0
    for p in paths:
        try:
            lines = open(p, encoding="utf-8").read().splitlines()
        except OSError:
            continue
        for ln in lines:
            try:
                u = json.loads(ln)
                t = dt.datetime.fromisoformat(str(u["t"]).replace("Z", "+00:00"))
            except Exception:
                continue
            if start <= t <= now:
                total += cost(u)
    return total, start


def next_reset(now):
    s = month_start(now)
    return dt.datetime(s.year + (s.month == 12), 1 if s.month == 12 else s.month + 1, 6, tzinfo=dt.timezone.utc)


def today_allowance(paths, now=None):
    """Pace the credit evenly to the next reset on the 6th: today may use what is left, shared over the days left."""
    now = now or dt.datetime.now(dt.timezone.utc)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    before, _ = spent(paths, midnight - dt.timedelta(microseconds=1)) if midnight > month_start(now) else (0.0, None)
    total, _ = spent(paths, now)
    days_left = max(1, (next_reset(now) - midnight).days)
    allow = max(0.0, CAP - HEADROOM - before) / days_left
    return total - before, allow, days_left


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] != "check":
        sys.exit(__doc__)
    total, start = spent(sys.argv[2:])
    left = CAP - total
    print(f"Claude API credits since {start:%d %b}: about ${total:.2f} used of ${CAP:.2f}, ${left:.2f} left")
    if left <= HEADROOM:
        print("SPEND STOP: monthly API credit limit reached, skipping the Claude call until the 6th")
        sys.exit(3)
    today, allow, days = today_allowance(sys.argv[2:])
    print(f"Today: about ${today:.2f} of a ${allow:.2f} daily share ({days} days to the reset on the 6th)")
    if today >= allow:
        print("SPEND PACE: today's even share of the credit is used, skipping the Claude call until midnight UTC")
        sys.exit(4)
