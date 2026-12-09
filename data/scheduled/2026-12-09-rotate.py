"""Owner, 9 Dec 2026 07:44: "rotate thru [today's great stories] as leads thru day from 0900".
Usage: python3 data/scheduled/2026-12-09-rotate.py SLOT   (SLOT = 0..5)
Sets that slot's story as lead until the next slot. Skips (prints SKIP) if the live lead was set less than 60
minutes ago by something outside this rotation (breaking news or the Harvey Toci court follow-up), so a fresher
lead is not knocked off early."""
import json, subprocess, sys, urllib.request
from datetime import datetime, timezone
ROT = [("beaulieu-exchange-data-centres-decision-delayed-chelmsford-planning", "2026-12-09T10:30:00Z"),
       ("great-burstead-1300-homes-redrow-scoping-opinion-basildon", "2026-12-09T12:00:00Z"),
       ("colchester-jumbo-water-tower-restoration-works-under-way-14m", "2026-12-09T13:30:00Z"),
       ("thurrock-taxi-fares-rise-proposal-licensing-committee-14-december", "2026-12-09T15:00:00Z"),
       ("leigh-ward-by-election-southend-10-december-eight-candidates-preview", "2026-12-09T16:30:00Z"),
       ("harlow-council-special-meeting-vote-asylum-private-rented-homes", "2026-12-09T21:45:00Z")]
slot = int(sys.argv[1]); sid, until = ROT[slot]
subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
subprocess.run(["git", "reset", "-q", "--hard", "origin/main"], check=True)
ed = json.load(open("edition.json"))
lead = ed.get("lead") or {}
ids = {s.get("id") for k in ("stories", "courts") for s in ed.get(k) or []}
if sid not in ids:
    print("SKIP: story not live", sid); sys.exit(0)
since = datetime.fromisoformat(str(lead.get("since", "1970-01-01T00:00:00Z")).replace("Z", "+00:00"))
age_min = (datetime.now(timezone.utc) - since).total_seconds() / 60
if lead.get("id") not in [r[0] for r in ROT] and lead.get("id") != "ongar-harvey-toci-death-man-to-face-court" and age_min < 60:
    print("SKIP: fresher lead", lead.get("id"), round(age_min)); sys.exit(0)
if lead.get("id") == "ongar-harvey-toci-death-man-to-face-court" and age_min < 60 and slot > 0:
    print("SKIP: Toci court follow-up is leading", round(age_min)); sys.exit(0)
r = subprocess.run([sys.executable, "tools/setlead.py", sid, until], capture_output=True, text=True)
print(r.stdout[-600:], r.stderr[-600:])
print("LEAD SET" if "PUSHED" in r.stdout else "ALERT: setlead did not push")
