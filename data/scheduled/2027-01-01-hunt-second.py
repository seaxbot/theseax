"""Owner, Thu 31 Dec 2026 21:39: the Castle Hedingham hunt story goes second, directly below the Happy New Year story, from 05:30 on Fri 1 Jan 2027 (until 12:00).
Waits for the morning shelf to publish it. Never takes the lead from another story. Safe to run twice."""
import json, os, subprocess, sys
LEAD = "happy-new-year-2027-from-the-seax-essex-dates-diary"
ID = "castle-hedingham-new-years-day-hunt-parade-protest-2027"
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
ed = json.load(open("edition.json", encoding="utf-8"))
if not any(s.get("id") == ID for s in ed["stories"]):
    sys.exit("WAITING: hunt story not live yet")
if (ed.get("lead") or {}).get("id") != LEAD:
    print("SECOND DONE: Happy New Year is not the lead, front page left as it is"); sys.exit(0)
if ((ed.get("frontPin") or [{}])[0] or {}).get("id") == ID:
    print("SECOND DONE (already)"); sys.exit(0)
r = subprocess.run([sys.executable, "tools/setlead.py", LEAD, "2027-01-01T12:00:00Z"], capture_output=True, text=True, timeout=900,
                   env=dict(os.environ, SEAX_NO_BRIEFING="1", FRONT_PIN=ID))
print(r.stdout[-500:], r.stderr[-300:])
print("SECOND DONE" if "PUSHED" in r.stdout else "STOP: not set, will try again")
