"""Owner, 15 Dec 2026 18:05: "vary lead from 1900 onwards wherever you see fit - all good stories".
Run from the checkout root at each hour 19:00-22:00 UK (UTC): python3 data/scheduled/2026-12-15-leads.py
Sets the lead for the hour due now (within 40 minutes), held until the next swap. Skips any story no longer live."""
import json, subprocess, sys
from datetime import datetime, timezone
ROTA = [  # (UTC hour, story id, hold until)
 (19, "essex-christmas-rail-shenfield-buses-forest-gate-c2c-grays-27-december", "2026-12-15T20:00:00Z"),
 (20, "lower-thames-crossing-highways-financing-bill-passes-commons-tolls-14-december", "2026-12-15T21:00:00Z"),
 (21, "basildon-hospital-stillbirths-urgent-review", "2026-12-15T22:00:00Z"),
 (22, "essex-county-council-supplier-data-breach-cyber-chief-audit-committee", "2026-12-16T06:00:00Z"),
]
now = datetime.now(timezone.utc)
due = [r for r in ROTA if r[0] == now.hour or (r[0] == now.hour + 1 and now.minute >= 50)]
if not due or now.strftime("%Y-%m-%d") != "2026-12-15": print("nothing due now"); sys.exit(0)
h, sid, until = due[0]
ed = json.load(open("edition.json"))
if sid not in {s["id"] for s in ed["stories"]}: print("SKIP: not live", sid); sys.exit(0)
if (ed.get("lead") or {}).get("id") == sid: print("ALREADY LEAD", sid); sys.exit(0)
subprocess.run(["git", "checkout", "-q", "--", "tools/__pycache__"])
r = subprocess.run(["python3", "tools/setlead.py", sid, until], capture_output=True, text=True)
print(r.stdout[-1500:], r.stderr[-800:])
subprocess.run(["git", "fetch", "-q", "origin", "main"])
lead = json.loads(subprocess.run(["git", "show", "origin/main:edition.json"], capture_output=True, text=True).stdout)["lead"]["id"]
print("LEAD SET" if lead == sid else "STOP: lead not set", sid)
