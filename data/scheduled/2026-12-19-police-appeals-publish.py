"""Owner, 19 Dec 2026 11:23: three Essex Police appeals, one an hour over three hours.
Publishes every queued story whose UTC slot has passed and that is not live yet (one per run, oldest first)."""
import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-19-police-appeals.json"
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
json.dump({"items": [it]}, open("/tmp/sched-appeals.json", "w"), ensure_ascii=False)
r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/sched-appeals.json", "--desk", "owner", "--author", "The Seax"],
                   capture_output=True, text=True, env=dict(os.environ, SEAX_NO_BRIEFING="1"), timeout=900)
print(r.stdout[-1500:]); print(r.stderr[-600:], file=sys.stderr)
if "PUSHED" not in r.stdout:
    sys.exit("STOP: publish failed")
print("PUBLISHED", it["id"])
