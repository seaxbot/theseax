"""Publishes the owner's council video stories at 05:30 on Wed 16 Dec 2026 (owner, 15 Dec 23:55: "select more to be
published with triple checks ... all for 0530"). Skips any story already live. Run from the checkout root."""
import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-16-0530-council-video.json"
s = json.load(open(F))
ed = json.load(open("edition.json"))
live = {x.get("id") for x in ed.get("stories", [])}
todo = [i for i in s["items"] if i["id"] not in live]
if not todo:
    sys.exit("ALREADY LIVE")
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
for i in todo: i["time"] = now; i["headlineAt"] = now
json.dump({"items": todo}, open("/tmp/sched-cv.json", "w"), ensure_ascii=False)
r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/sched-cv.json", "--desk", "owner", "--author", "The Seax (owner)"],
                   capture_output=True, text=True, env=dict(os.environ, SEAX_NO_BRIEFING="1"), timeout=900)
print(r.stdout[-2000:]); print(r.stderr[-800:], file=sys.stderr)
if "PUSHED" not in r.stdout: sys.exit("STOP: publish failed")
