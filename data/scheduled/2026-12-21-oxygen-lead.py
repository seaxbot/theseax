"""Owner, Mon 21 Dec 2026 08:48: "move [the oxygen coroner story] to the lead from 1700 if nothing else big".
At 17:00: make ct-inq-pfd-thomas-202612 the lead until 05:45 Tue, UNLESS something big already holds the lead:
an owner-set lead chosen after 09:00 today, or a Breaking story published after 15:00 today. Then it skips and says why."""
import json, os, subprocess, sys, datetime
n = datetime.datetime.now(datetime.timezone.utc)
if not ("202612211655" <= n.strftime("%Y%m%d%H%M") <= "202612211830"):
    sys.exit("outside 16:55-18:30 window, skipping")
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
ed = json.load(open("edition.json"))
ID = "ct-inq-pfd-thomas-202612"
lead = ed.get("lead") or {}
if lead.get("id") == ID:
    sys.exit("done already")
if not any(s.get("id") == ID for s in ed.get("stories") or []):
    sys.exit("SKIPPED: oxygen story not in the edition")
if lead.get("ownerUntil") and str(lead.get("since", "")) >= "2026-12-21T09:00" and str(lead.get("ownerUntil")) > n.strftime("%Y-%m-%dT%H:%M"):
    sys.exit(f"SKIPPED: owner lead {lead.get('id')} set after 09:00 still holds")
big = [s for s in ed.get("stories") or [] if (s.get("tag") == "Breaking") and str(s.get("time", "")) >= "2026-12-21T15:00"]
if big:
    sys.exit(f"SKIPPED: breaking story {big[0]['id']}")
env = dict(os.environ, SEAX_NO_BRIEFING="1")
r = subprocess.run(["python3", "tools/setlead.py", ID, "2026-12-22T05:45:00Z"], capture_output=True, text=True, env=env, timeout=900)
print(r.stdout[-500:], r.stderr[-300:])
