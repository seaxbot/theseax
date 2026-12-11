"""Publishes the four council video stories (Thurrock agency staff, Tilbury green belt, Colchester budget, Chelmsford
community transport) at 05:30 on Fri 11 Dec 2026 (owner, 10 Dec 23:43). All four are triple checked and stamped.
Run from the checkout root."""
import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-11-council-video-four.json"
s = json.load(open(F)); IDS = [i["id"] for i in s["items"]]
env = dict(os.environ, SEAX_NO_BRIEFING="1")
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
ed = json.load(open("edition.json"))
live_ids = {x.get("id") for x in ed.get("stories", [])}
items = [i for i in s["items"] if i["id"] not in live_ids]
if not items: sys.exit("Already live")
for i in items: i["time"] = now; i["headlineAt"] = now
json.dump({"items": items}, open("/tmp/council-video-four.json", "w"), ensure_ascii=False)
for attempt in range(3):
    subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
    base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/council-video-four.json", "--desk", "owner", "--base", base],
                       capture_output=True, text=True, env=env, timeout=600)
    print(r.stdout[-1500:]); print(r.stderr[-800:], file=sys.stderr)
    if "PUSHED" in r.stdout: break
else:
    sys.exit("STOP: publish failed")
ed = json.load(open("edition.json"))
for ID in IDS:
    live = next((x for x in ed["stories"] if x["id"] == ID), None)
    print("LIVE" if live else "STOP: not in edition", ID, (len(live.get("body") or []) if live else 0), "paragraphs")
