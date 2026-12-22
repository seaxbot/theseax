#!/usr/bin/env python3
"""Has a story already been posted in these Facebook groups? (owner, 22 Dec 2026: "ensure nothing is repeated")
    python3 tools/fbcheck.py <story id> <group key> [<group key> ...]
Reads the log and the archive. Prints OK or REPEAT for each group; exit 1 if any is a repeat.
The Christmas services guide may go to a group once a day until 25 Dec; every other story once ever."""
import json, os, sys
from datetime import datetime, timezone
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
def posts(f):
    try: d = json.load(open(os.path.join(D, f), encoding="utf-8"))
    except FileNotFoundError: return []
    return d if isinstance(d, list) else d.get("posts", [])
if len(sys.argv) < 3: sys.exit(__doc__)
sid, keys = sys.argv[1], sys.argv[2:]
day = lambda t: datetime.fromtimestamp(t / 1000, timezone.utc)
today, bad = datetime.now(timezone.utc).date(), 0
P = [p for f in ("fb-group-log-archive.json", "fb-group-log.json") for p in posts(f) if p.get("s") == sid and isinstance(p.get("t"), (int, float))]
for k in keys:
    h = [p for p in P if p.get("g") == k and (sid != "christmas-services" or day(p["t"]).date() == today)]
    bad += bool(h)
    print(("REPEAT " if h else "OK     ") + k + (f" (posted {day(h[-1]['t']):%d %b %H:%M}, {h[-1].get('result')})" if h else ""))
sys.exit(1 if bad else 0)
