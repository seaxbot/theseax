"""Publishes the owner's NHS Essex Steps to Safety story at 10:00 on Sat 19 Dec 2026 (owner, 18 Dec 16:56:
"Put live tomorrow from 10am - quite high up"), then places it third in the front row. Does nothing if already live."""
import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-19-nhs-essex-steps-to-safety.json"
s = json.load(open(F)); ID = s["items"][0]["id"]
ed = json.load(open("edition.json"))
if any(x.get("id") == ID for x in ed.get("stories", [])):
    sys.exit("ALREADY LIVE")
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
for i in s["items"]: i["time"] = now; i["headlineAt"] = now
json.dump({"items": s["items"]}, open("/tmp/sched-items.json", "w"), ensure_ascii=False)
env = dict(os.environ, SEAX_NO_BRIEFING="1")
r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/sched-items.json", "--desk", "owner", "--author", "The Seax (owner)"],
                   capture_output=True, text=True, env=env, timeout=900)
print(r.stdout[-1500:]); print(r.stderr[-800:], file=sys.stderr)
if "PUSHED" not in r.stdout: sys.exit("STOP: publish failed")
# quite high up: third in front (after the first two)
ed = json.load(open("edition.json"))
f = ed.get("front") or []
if ID in f: f.remove(ID)
f.insert(min(2, len(f)), ID); ed["front"] = f
json.dump(ed, open("/tmp/sched-ed.json", "w"), ensure_ascii=False)
base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
r = subprocess.run(["python3", "tools/publish.py", "--edition", "/tmp/sched-ed.json", "--base", base, "--desk", "owner", "--author", "The Seax (owner)"],
                   capture_output=True, text=True, env=env, timeout=900)
print(r.stdout[-800:])
