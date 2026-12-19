"""Owner, 19 Dec 2026 00:55: "write up the southend 2-1 loss as a story for 0500". Publishes the Fylde report once its slot has passed."""
import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-19-southend-fylde.json"
items = json.load(open(F))
ed = json.load(open("edition.json"))
live = {s.get("id") for s in ed.get("stories", [])}
now = datetime.datetime.now(datetime.timezone.utc)
due = [i for i in items if i["id"] not in live and datetime.datetime.fromisoformat(i["slot"].replace("Z", "+00:00")) <= now]
if all(i["id"] in live for i in items):
    sys.exit("ALL LIVE")
if not due:
    sys.exit("nothing due now")
it = dict(due[0]); it.pop("slot", None)
t = now.strftime("%Y-%m-%dT%H:%M:%SZ"); it["time"] = t; it["headlineAt"] = t
json.dump({"items": [it]}, open("/tmp/sched-fylde.json", "w"), ensure_ascii=False)
r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/sched-fylde.json", "--desk", "owner", "--author", "The Seax", "--dupes-ok", it["id"]],
                   capture_output=True, text=True, env=dict(os.environ, SEAX_NO_BRIEFING="1"), timeout=900)
print(r.stdout[-1500:]); print(r.stderr[-600:], file=sys.stderr)
if "PUSHED" not in r.stdout:
    sys.exit("STOP: publish failed")
print("PUBLISHED", it["id"])
