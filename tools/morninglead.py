"""Fresh lead at 05:55 every day (owner, 18 Dec 2026 22:28: "Make a fresh lead based on what we have on site at 0555
every day"). Run free by .github/workflows/morning-lead.yml. Picks the strongest hard-news story on the site that did
not lead yesterday evening or overnight, and holds it until 07:30 UK so the 06:15 newsroom keeps it unless bigger news
breaks. Prints the choice; does nothing if no story qualifies.

Choice: stories (not sport, not link-only) with weight 6 or more, headline in the last 30 hours, not the current lead
and not a lead in the last 12 hours, not a soft or festive filler. Score = weight minus one point per 8 hours of age.
"""
import json, os, re, subprocess, sys
from datetime import datetime, timezone, timedelta

ed = json.load(open("edition.json"))
now = datetime.now(timezone.utc)
P = lambda s: datetime.fromisoformat(str(s).replace("Z", "+00:00"))
lead = ed.get("lead") or {}
_m = now.hour * 60 + now.minute
if not (350 <= _m <= 435) and not os.environ.get("DRY"):
    sys.exit("outside 05:50-07:15, skipping (GitHub ran late)")
if str(lead.get("since", ""))[:10] == now.strftime("%Y-%m-%d") and str(lead.get("since", ""))[11:13] in ("05", "06"):
    sys.exit("fresh lead already set this morning")
# an owner-set lead still in force is never replaced by this job (it did so at 06:01 on 25 Dec 2026)
if lead.get("ownerUntil") and P(lead["ownerUntil"]) > now + timedelta(minutes=20):
    sys.exit("owner-set lead holds until " + lead["ownerUntil"] + ", left as it is")
recent = {h["id"] for h in (lead.get("history") or []) if P(h["at"]) > now - timedelta(hours=12)}
recent.add(lead.get("id"))
SOFT = re.compile(r"christmas lights|festive|grotto|panto|what's on|light trail|sponsored", re.I)
def t(s):
    try: return max(P(s.get("headlineAt") or s["time"]), P(s["time"]))
    except Exception: return datetime(2000, 1, 1, tzinfo=timezone.utc)
cands = []
for s in ed.get("stories", []):
    if s.get("linkOnly") or s["id"] in recent or (s.get("weight") or 0) < 6: continue
    if s.get("place") == "Christmas" or s.get("tag") in ("Christmas", "What's On", "Community", "Sponsored") or SOFT.search(s.get("headline", "")): continue
    age = (now - t(s)).total_seconds() / 3600
    if age > 30: continue
    cands.append(((s.get("weight") or 0) - age / 8, s))
if not cands:
    sys.exit("no story qualifies; lead left as it is")
cands.sort(key=lambda x: x[0], reverse=True)
best = cands[0][1]
print("FRESH LEAD", best["id"], "|", best["headline"])
until = (now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=2, minutes=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
if os.environ.get("DRY"): sys.exit(0)
r = subprocess.run(["python3", "tools/setlead.py", best["id"], until], capture_output=True, text=True)
print(r.stdout[-600:], r.stderr[-300:])
