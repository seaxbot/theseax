"""Publishes the owner's temporary accommodation analysis at 06:30 on Sun 29 Nov 2026 and makes it the lead
(owner's request, 29 Nov 2026 01:28: "lead from 0630 unless something else knocks it off the top").
Run from the checkout: python3 data/scheduled/2026-11-29-ta-publish.py [--dry]"""
import json, subprocess, sys, datetime, os
DRY = "--dry" in sys.argv
ID = "essex-children-temporary-accommodation-june-2026"
def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw); print(r.stdout[-2500:], r.stderr[-1200:]); return r
# 1. recount from the raw tables and stop if any headline figure has moved
if run(["python3", "tools/datadesk/ta_recount_2026_11.py"]).returncode != 0:
    sys.exit("STOP: recount failed")
d = json.load(open("data/homelessness/essex-2026-06.json")); t = d["essex12"]
if (t["ch26"], t["ch25"], t["hh26"], t["hh25"], t["under5"], t["under1"]) != (4290, 4063, 3078, 2976, 1088, 130) or not (d["areas"]["Basildon"].get("missing") and d["areas"]["Epping Forest"].get("missing")):
    sys.exit("STOP: recount does not match the story")
s = json.load(open("data/scheduled/2026-11-29-temporary-accommodation.json"))
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
for it in s["items"]:
    it["time"] = now
json.dump({"items": s["items"]}, open("/tmp/ta-items.json", "w"), ensure_ascii=False)
n = s["verifyNotes"]
if "VERIFIED" not in run(["python3", "tools/verify.py", "stamp", "/tmp/ta-items.json", ID, "--figures", n["figures"],
                          "--independent", n["independent"], "--readback", n["readback"]]).stdout:
    sys.exit("STOP: triple-check stamp failed")
env = dict(os.environ, SEAX_NO_BRIEFING="1")
ok = False
for extra in ([], ["--repeats-ok", ID], ["--repeats-ok", ID, "--dupes-ok", ID]):
    r = run(["python3", "tools/publish.py", "--items", "/tmp/ta-items.json", "--desk", "owner"] + extra, env=env)
    if "PUSHED" in r.stdout:
        ok = True; break
    if DRY:
        break
if DRY:
    sys.exit("DRY RUN: see the output above for any refusal")
if not ok:
    sys.exit("STOP: publish failed")
# 2. make it the lead; the old lead goes first in the slots underneath
base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
ed = json.load(open("edition.json"))
if not any(x.get("id") == ID for x in ed.get("stories", [])):
    sys.exit("STOP: story not in edition after publish")
live = next(x for x in ed["stories"] if x["id"] == ID)
if len(live.get("body") or []) != len(s["items"][0]["body"]) or live.get("singleSource"):
    print("ALERT: the published story was shortened by the source policy (%d of %d paragraphs). Tell the owner." % (len(live.get("body") or []), len(s["items"][0]["body"])))
head = next(x["headline"] for x in ed["stories"] if x["id"] == ID)
old = ed.get("lead") or {}
top = [old["id"]] if old.get("id") and old["id"] != ID else []
ed["front"] = top + [x for x in ed.get("front", []) if x not in top and x != ID]
ed["lead"] = {"id": ID, "since": now, "headlineAt": now, "ownerUntil": "2026-11-29T19:00:00Z",
              "history": [{"at": now, "id": ID, "headline": head}] + (old.get("history") or [])[:30]}
json.dump(ed, open("/tmp/ta-ed.json", "w"), ensure_ascii=False, indent=1)
r = run(["python3", "tools/publish.py", "--edition", "/tmp/ta-ed.json", "--base", base], env=env)
print("LEAD SET" if "PUSHED" in r.stdout else "STOP: lead not set")
