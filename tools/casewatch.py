"""Court follow-up list (owner, 29 Nov 2026: follow our own court stories to the end). Prints, for the morning email
and the newsroom: hearings in the diary for the next 3 days, hearings whose date has passed in the last 10 days (so a
result may be due), and stories from the last 45 days whose headline says someone was charged or is due in court and
that have no entry in the hearings diary. Reads only; changes nothing. Run: python3 tools/casewatch.py"""
import json, os, re
from datetime import datetime, timedelta, timezone
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ed = json.load(open(os.path.join(ROOT, "edition.json")))
ar = json.load(open(os.path.join(ROOT, "data", "archive.json")))
now = datetime.now(timezone.utc)
def t(x):
    try:
        return datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    except Exception:
        return None
hs = [(t(h.get("date")), h) for h in ed.get("hearings", []) if t(h.get("date"))]
print("HEARINGS IN THE NEXT 3 DAYS")
for d, h in sorted(hs, key=lambda x: x[0]):
    if now - timedelta(hours=6) <= d <= now + timedelta(days=3):
        print("  %s  %s  %s  %s" % (d.strftime("%a %d %b %H:%M"), h.get("court"), h.get("title"), h.get("url")))
print("HEARINGS PASSED IN THE LAST 10 DAYS (check for a result)")
for d, h in sorted(hs, key=lambda x: x[0]):
    if now - timedelta(days=10) <= d < now - timedelta(hours=6):
        print("  %s  %s  %s  %s" % (d.strftime("%a %d %b"), h.get("court"), h.get("title"), h.get("url")))
known = " ".join(str(h.get("title", "")) + " " + str(h.get("url", "")) for _, h in hs).lower()
rx = re.compile(r"\b(charged|due in court|to appear|appears? in court|remanded|denies|pleads?|(?:face|faces|stand|stands|on) trial|trial (?:date|set|in|at|of)|awaits sentence|to be sentenced)\b", re.I)
done = re.compile(r"\b(jailed|sentenced|banned|fined|cleared|acquitted|convicted|guilty)\b", re.I)
print("CHARGE AND COURT STORIES IN THE LAST 45 DAYS WITH NO DIARY ENTRY (find the next hearing date)")
seen = set()
rows = [(k, r.get("h"), r.get("first")) for k, r in ar.items() if isinstance(r, dict)]
rows += [(i.get("id"), i.get("headline"), i.get("time")) for sec in ("stories", "courts", "official") for i in ed.get(sec, [])]
for sid, h, first in sorted(rows, key=lambda x: str(x[2]), reverse=True):
    d = t(first)
    if not h or not d or sid in seen or d < now - timedelta(days=45):
        continue
    seen.add(sid)
    if rx.search(h) and not done.search(h):
        words = [w for w in re.findall(r"[a-z]{5,}", h.lower()) if w not in ("charged", "court", "essex", "police")][:3]
        if not (words and all(w in known for w in words[:2])):
            print("  %s  %s  https://theseax.com/story/%s/" % (d.strftime("%d %b"), h, sid))
