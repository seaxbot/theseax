"""Publishes the Brentwood parking fines vote story at 06:00 on Wed 9 Dec 2026 (owner, 7 Dec 2026 20:43). Not the lead
(Harvey Toci leads that morning). Run from the checkout root."""
import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-09-brentwood-parking-fines.json"
s = json.load(open(F)); ID = s["items"][0]["id"]
env = dict(os.environ, SEAX_NO_BRIEFING="1")
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
ed = json.load(open("edition.json"))
if any(x.get("id") == ID for x in ed.get("stories", [])): sys.exit("Already live")
for i in s["items"]: i["headlineAt"] = now
json.dump({"items": s["items"]}, open("/tmp/brentwood-parking.json", "w"), ensure_ascii=False)
for attempt in range(3):
    subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
    base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/brentwood-parking.json", "--desk", "owner", "--base", base],
                       capture_output=True, text=True, env=env, timeout=600)
    print(r.stdout[-1200:]); print(r.stderr[-600:], file=sys.stderr)
    if "PUSHED" in r.stdout: break
else:
    sys.exit("STOP: publish failed")
ed = json.load(open("edition.json"))
live = next((x for x in ed["stories"] if x["id"] == ID), None)
print("LIVE" if live else "STOP: not in edition", (len(live.get("body") or []) if live else 0), "paragraphs")
