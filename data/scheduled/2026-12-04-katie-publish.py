"""Owner, 1 Dec 2026: publish Katie Vacani's paid feature at 06:00 on Fri 4 Dec (release day). Its front-page box
(data/sponsored.json) and Christmas in Essex slot (data/xmas-featured.json) switch themselves on at 06:00.
Run from the checkout root. Prints PUBLISHED, or STOP:/ALERT: lines."""
import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-04-katie-vacani.json"
s = json.load(open(F)); it = s["items"][0]; ID = it["id"]
env = dict(os.environ, SEAX_NO_BRIEFING="1")
ed = json.load(open("edition.json"))
if any(x.get("id") == ID for x in ed.get("stories", [])):
    sys.exit("PUBLISHED (already)")
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
it["time"] = now; it["headlineAt"] = now
json.dump({"items": [it]}, open("/tmp/katie-items.json", "w"), ensure_ascii=False)
r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/katie-items.json", "--desk", "owner"], capture_output=True, text=True, env=env, timeout=600)
print(r.stdout[-1500:]); print(r.stderr[-600:], file=sys.stderr)
if "PUSHED" not in r.stdout: sys.exit("STOP: publish failed")
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
ed = json.load(open("edition.json"))
live = next((x for x in ed.get("stories", []) if x["id"] == ID), None)
if not live: sys.exit("ALERT: the feature is not in the main story list after publishing")
if len(live.get("body") or []) != len(it["body"]): print("ALERT: the feature was shortened (%d of %d paragraphs)" % (len(live.get("body") or []), len(it["body"])))
print("PUBLISHED")
