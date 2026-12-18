"""Owner, 15 Dec 2026 17:49: generic Christmas stories (from Pressat releases) as fillers over 23 to 26 December,
spaced out, timeless, no exact places outside Essex. Each story in stories.json has a "slot" (UTC).
Run from the checkout root: python3 data/scheduled/2026-12-christmas-fillers/publish.py
Publishes every story whose slot is within the last 90 minutes (or 10 minutes ahead) and is not yet live."""
import json, os, subprocess, sys
from datetime import datetime, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "stories.json")))
now = datetime.now(timezone.utc)
P = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")
live = {s["id"] for s in json.load(open("edition.json")).get("stories", [])}
due = [s for s in S if -600 <= (now - P(s["slot"])).total_seconds() <= 43200 and s["id"] not in live]
if not due: print("nothing due now"); sys.exit(0)
for s in due:
    s = dict(s); s.pop("slot")
    s["time"] = s["headlineAt"] = s["freshAt"] = s["updated"] = iso(now)
    json.dump({"items": [s]}, open("/tmp/filler.json", "w"), ensure_ascii=False)
    subprocess.run(["git", "checkout", "-q", "--", "tools/__pycache__"])
    r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/filler.json", "--desk", "owner"], capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-1500:])
    print("PUBLISHED" if "PUSHED" in r.stdout else "STOP: publish failed", s["id"])
