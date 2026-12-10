"""Owner, 10 Dec 2026 00:04: publish the seven council-video stories over 48 hours, Highlands Farm exclusive first at 06:00.
Run from the checkout root: python3 data/scheduled/2026-12-10-panel/publish.py  (picks the slot due now, within 50 minutes)."""
import json, os, subprocess, sys
from datetime import datetime, timezone, timedelta
HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "stories.json")))
now = datetime.now(timezone.utc)
iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")
P = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
LEAD_AT, LEAD_UNTIL = P("2026-12-10T08:00:00Z"), "2026-12-10T12:00:00Z"
HH = S[0]["id"]
def run(cmd):
    print("$", " ".join(cmd)); r = subprocess.run(cmd, capture_output=True, text=True); print(r.stdout[-3000:], r.stderr[-2000:]); return r
ed = json.load(open("edition.json"))
live = {s["id"] for s in ed.get("stories", [])}
if abs((now - LEAD_AT).total_seconds()) <= 3000:
    print("lead slot: cancelled by owner 10 Dec 07:36 (keep Highlands Farm second, not the lead)"); sys.exit(0)
    if HH in live and (ed.get("lead") or {}).get("id") != HH:
        r = run(["python3", "tools/setlead.py", HH, LEAD_UNTIL]); print("LEAD SET" if r.returncode == 0 else "STOP: setlead failed")
    else: print("lead slot: nothing to do")
    sys.exit(0)
due = [s for s in S if abs((now - P(s["slot"])).total_seconds()) <= 3000]
if not due: print("nothing due now"); sys.exit(0)
s = dict(due[0]); s.pop("slot")
if s["id"] in live: print("ALREADY LIVE", s["id"]); sys.exit(0)
s["time"] = s["headlineAt"] = iso(now)
json.dump({"items": [s]}, open("/tmp/panel-item.json", "w"), ensure_ascii=False, indent=1)
env = dict(os.environ, SEAX_NO_BRIEFING="1")
base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/panel-item.json", "--desk", "owner", "--base", base], env=env, capture_output=True, text=True)
print(r.stdout[-4000:], r.stderr[-2000:])
if "PUSHED" not in r.stdout: print("STOP: publish failed"); sys.exit(1)
if s["id"] == HH:   # exclusive: first slot under the lead until the lead swap at 08:00
    subprocess.run(["git", "pull", "-q", "--rebase", "origin", "main"])
    r = run(["env", "FRONT_PIN=" + HH, "PIN_UNTIL=2026-12-10T12:00:00Z", "true"])
    ed = json.load(open("edition.json"))
    ed["frontPin"] = [{"id": HH, "until": "2026-12-10T12:00:00Z"}] + [p for p in (ed.get("frontPin") or []) if p.get("id") != HH]
    json.dump(ed, open("edition.json", "w"), ensure_ascii=False, indent=1)
    subprocess.run(["git", "add", "edition.json"]); subprocess.run(["git", "-c", "user.name=seaxbot", "-c", "user.email=seaxbot@users.noreply.github.com", "commit", "-qm", "Front: pin Highlands Farm exclusive"])
    for i in range(4):
        if subprocess.run(["git", "pull", "-q", "--rebase", "origin", "main"]).returncode == 0 and subprocess.run(["git", "push", "-q", "origin", "HEAD:main"]).returncode == 0: break
    base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    json.dump({"items": []}, open("/tmp/none.json", "w"))
    r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/none.json", "--desk", "owner", "--base", base], env=env, capture_output=True, text=True); print(r.stdout[-800:])
print("PUBLISHED", s["id"])
