"""Publishes the owner's HMP Chelmsford death story at 05:30 on Wed 16 Dec 2026 (owner, 15 Dec 23:49).
Does nothing if the story is already live. Run from the checkout root."""
import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-16-hmp-chelmsford-death.json"
s = json.load(open(F)); ID = s["items"][0]["id"]
ed = json.load(open("edition.json"))
if any(x.get("id") == ID for x in ed.get("stories", [])):
    sys.exit("ALREADY LIVE")
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
for i in s["items"]: i["time"] = now; i["headlineAt"] = now
json.dump({"items": s["items"]}, open("/tmp/sched-items.json", "w"), ensure_ascii=False)
r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/sched-items.json", "--desk", "owner", "--author", "The Seax (owner)"],
                   capture_output=True, text=True, env=dict(os.environ, SEAX_NO_BRIEFING="1"), timeout=600)
print(r.stdout[-1500:]); print(r.stderr[-800:], file=sys.stderr)
if "PUSHED" not in r.stdout: sys.exit("STOP: publish failed")
