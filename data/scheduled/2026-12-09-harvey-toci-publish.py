"""Publishes the on-the-day Harvey Toci court story at 05:59 on Wed 9 Dec 2026 and makes it the lead
(owner, 7 Dec 2026 17:13: "Put live on Wednesday 0559 (that day story lead)"). Run from the checkout root."""
import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-09-harvey-toci-court.json"
s = json.load(open(F)); ID = s["items"][0]["id"]
env = dict(os.environ, SEAX_NO_BRIEFING="1")
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=600)
    print(r.stdout[-1500:]); print(r.stderr[-800:], file=sys.stderr); return r
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
ed = json.load(open("edition.json"))
if True:
    for i in s["items"]: i["updated"] = now; i["headlineAt"] = now
    json.dump({"items": s["items"]}, open("/tmp/toci-items.json", "w"), ensure_ascii=False)
    r = run(["python3", "tools/publish.py", "--items", "/tmp/toci-items.json", "--desk", "owner"])
    if "PUSHED" not in r.stdout: sys.exit("STOP: publish failed")
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
ed = json.load(open("edition.json"))
live = next((x for x in ed["stories"] if x["id"] == ID), None)
if not live: sys.exit("STOP: story not in edition after publish")
if len(live.get("body") or []) != len(s["items"][0]["body"]):
    print("ALERT: the published story was shortened (%d of %d paragraphs). Tell the owner." % (len(live.get("body") or []), len(s["items"][0]["body"])))
old = ed.get("lead") or {}
if old.get("id") == ID: sys.exit("Already leading")
top = [old["id"]] if old.get("id") else []
ed["front"] = top + [x for x in ed.get("front", []) if x not in top and x != ID]
ed["lead"] = {"id": ID, "since": now, "headlineAt": now, "ownerUntil": "2026-12-09T13:00:00Z",
              "history": [{"at": now, "id": ID, "headline": live["headline"]}] + (old.get("history") or [])[:30]}
json.dump(ed, open("/tmp/toci-ed.json", "w"), ensure_ascii=False, indent=1)
r = run(["python3", "tools/publish.py", "--edition", "/tmp/toci-ed.json", "--base", base])
print("LEAD SET" if "PUSHED" in r.stdout else "STOP: lead not set")
