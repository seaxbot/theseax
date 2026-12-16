"""Publishes the owner's council video stories at 05:30 on Wed 16 Dec 2026 (owner, 15 Dec 23:55: "select more to be
published with triple checks ... all for 0530"). Skips any story already live. Run from the checkout root."""
import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-16-0530-council-video.json"
s = json.load(open(F))
ed = json.load(open("edition.json"))
live = {x.get("id") for x in ed.get("stories", [])}
todo = [i for i in s["items"] if i["id"] not in live]
if not todo:
    sys.exit("ALREADY LIVE")
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
for i in todo: i["time"] = now; i["headlineAt"] = now
json.dump({"items": todo}, open("/tmp/sched-cv.json", "w"), ensure_ascii=False)
r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/sched-cv.json", "--desk", "owner", "--author", "The Seax (owner)"],
                   capture_output=True, text=True, env=dict(os.environ, SEAX_NO_BRIEFING="1"), timeout=900)
print(r.stdout[-2000:]); print(r.stderr[-800:], file=sys.stderr)
if "PUSHED" not in r.stdout: sys.exit("STOP: publish failed")

# Owner, 16 Dec 00:09 ("You decide"): Thurrock section 106 story leads at 05:30, HMP Chelmsford death story first under
# it, held until 10:00. Skipped if data/scheduled/2026-12-16-no-lead-change exists (05:00 desk found a bigger story).
if not os.path.exists("data/scheduled/2026-12-16-no-lead-change"):
    LEAD = "thurrock-council-section-106-2m-expired-14m-developer-money-audit"
    PIN = "hmp-chelmsford-dean-maynard-death-prisons-ombudsman-investigation"
    ed = json.load(open("edition.json"))
    if (ed.get("lead") or {}).get("id") != LEAD:
        r = subprocess.run(["python3", "tools/setlead.py", LEAD, "2026-12-16T10:00:00Z"], capture_output=True, text=True,
                           env=dict(os.environ, FRONT_PIN=PIN, PIN_UNTIL="2026-12-16T10:00:00Z"), timeout=900)
        print(r.stdout[-800:]); print(r.stderr[-400:], file=sys.stderr)
