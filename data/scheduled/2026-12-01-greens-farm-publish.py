"""Publishes the owner's Greens Farm Lane inquiry opening-day story at 06:05 on Tue 1 Dec 2026 (owner, 30 Nov 21:54).
Run from the checkout: python3 data/scheduled/2026-12-01-greens-farm-publish.py [--dry]"""
import json, subprocess, sys, datetime, os
DRY = "--dry" in sys.argv
ID = "billericay-greens-farm-lane-310-homes-inquiry-opens"
now_dt = datetime.datetime.now(datetime.timezone.utc)
if not DRY and not (datetime.datetime(2026, 12, 1, 5, 0, tzinfo=datetime.timezone.utc) <= now_dt <= datetime.datetime(2026, 12, 1, 9, 45, tzinfo=datetime.timezone.utc)):
    sys.exit("STOP: outside the window (05:00 to 09:45 UK on 1 Dec 2026); the story is written for the morning the inquiry opens")
s = json.load(open("data/scheduled/2026-12-01-greens-farm-inquiry.json"))
now = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
for it in s["items"]:
    it["time"] = now
json.dump({"items": s["items"]}, open("/tmp/gf-items.json", "w"), ensure_ascii=False)
env = dict(os.environ, SEAX_NO_BRIEFING="1")
ok = False
for extra in ([], ["--repeats-ok", ID], ["--repeats-ok", ID, "--dupes-ok", ID]):
    r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/gf-items.json", "--desk", "owner"] + extra, capture_output=True, text=True, env=env)
    print(r.stdout[-2500:], r.stderr[-1200:])
    if "PUSHED" in r.stdout:
        ok = True; break
    if DRY:
        break
if DRY:
    sys.exit("DRY RUN: see the output above for any refusal")
if not ok:
    sys.exit("STOP: publish failed")
ed = json.load(open("edition.json"))
live = next((x for x in ed.get("stories", []) if x.get("id") == ID), None)
if not live:
    sys.exit("STOP: story not in edition after publish")
if len(live.get("body") or []) != len(s["items"][0]["body"]) or live.get("singleSource"):
    print("ALERT: the published story was shortened (%d of %d paragraphs). Tell the owner." % (len(live.get("body") or []), len(s["items"][0]["body"])))
print("PUBLISHED", ID, now)
