"""Publishes the owner's Robert the Bruce and Writtle Christmas feature at 08:00 on Sat 26 Dec 2026 and puts it in
the first slot under the lead (owner, 30 Nov 2026: "don't bury it", then 08:50 "don't lead with it but put it near top").
Run from the checkout root."""
import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-26-bruce-writtle.json"
s = json.load(open(F)); ID = s["items"][0]["id"]
env = dict(os.environ, SEAX_NO_BRIEFING="1")
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=600)
    print(r.stdout[-1500:]); print(r.stderr[-800:], file=sys.stderr); return r
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
ed = json.load(open("edition.json"))
if not any(x.get("id") == ID for x in ed.get("stories", [])):
    for i in s["items"]: i["time"] = now
    json.dump({"items": s["items"]}, open("/tmp/bruce-items.json", "w"), ensure_ascii=False)
    r = run(["python3", "tools/publish.py", "--items", "/tmp/bruce-items.json", "--desk", "owner"])
    if "PUSHED" not in r.stdout: sys.exit("STOP: publish failed")
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
ed = json.load(open("edition.json"))
live = next((x for x in ed["stories"] if x["id"] == ID), None)
if not live: sys.exit("STOP: story not in edition after publish")
if len(live.get("body") or []) != len(s["items"][0]["body"]):
    print("ALERT: the published story was shortened (%d of %d paragraphs). Tell the owner." % (len(live.get("body") or []), len(s["items"][0]["body"])))
# Not the lead (owner, 30 Nov 2026 08:50: "don't lead with it but put it near top"): first slot under the lead.
if (ed.get("lead") or {}).get("id") == ID:
    sys.exit("ALERT: the feature is the lead; the owner asked for it not to lead")
if (ed.get("front") or [None])[0] == ID: sys.exit("FRONT SET (already)")
ed["front"] = [ID] + [x for x in ed.get("front", []) if x != ID]
json.dump(ed, open("/tmp/bruce-ed.json", "w"), ensure_ascii=False, indent=1)
r = run(["python3", "tools/publish.py", "--edition", "/tmp/bruce-ed.json", "--base", base])
print("FRONT SET" if "PUSHED" in r.stdout else "STOP: front slot not set")
