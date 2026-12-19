#!/usr/bin/env python3
"""Hard spending stop for the owner's monthly Claude API credits.

Owner, 19 Dec 2026 01:03: "stay under $99.50 worth... it resets on 6th of every month".
Every job that calls the Claude API runs `python3 tools/apispend.py check LOG...` first and skips its call if this
exits non-zero. LOG files are the jobs' usage logs (one JSON line per call with t, input_tokens, output_tokens):
feed-data:triage-usage.jsonl and fb-queue:usage.jsonl. Prices: Claude Haiku 5.5, platform.claude.com pricing,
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


def cost(u):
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
            if t >= start:
                total += cost(u)
    return total, start


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] != "check":
        sys.exit(__doc__)
    total, start = spent(sys.argv[2:])
    left = CAP - total
    print(f"Claude API credits since {start:%d %b}: about ${total:.2f} used of ${CAP:.2f}, ${left:.2f} left")
    if left <= HEADROOM:
        print("SPEND STOP: monthly API credit limit reached, skipping the Claude call until the 6th")
        sys.exit(3)
