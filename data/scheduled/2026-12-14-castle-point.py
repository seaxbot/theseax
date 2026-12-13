"""Owner, Sun 13 Dec 2026 22:02-22:05: publish the Castle Point Green Belt vote preview at 05:45 Mon 14 Dec as the
morning lead. No long hold ("judge on merit"): the owner hold ends at 07:00 UTC, then normal ranking decides.
Run from the repo root: python3 data/scheduled/2026-12-14-castle-point.py"""
import json, os, subprocess, sys, datetime
CP = "castle-point-green-belt-vote-special-council-castle-point-plan-14-december"
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
subprocess.run(["git", "reset", "-q", "--hard", "origin/main"], check=True)
e = json.load(open("edition.json"))
if not any(x["id"] == CP for x in e["stories"]):
    s = json.load(open("data/scheduled/2026-12-14-castle-point.json"))["items"][0]
    s["time"] = s["freshAt"] = s["updated"] = s["headlineAt"] = now
    json.dump({"items": [s]}, open("/tmp/cp.json", "w"), ensure_ascii=False)
    r = subprocess.run([sys.executable, "tools/publish.py", "--items", "/tmp/cp.json", "--desk", "owner", "--dupes-ok", CP], capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-600:])
    if "PUSHED" not in r.stdout: sys.exit("STOP: Castle Point publish failed")
subprocess.run([sys.executable, "tools/setlead.py", CP, "2026-12-14T07:00:00Z"])
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
e = json.load(open("edition.json"))
print("LEAD SET" if (e.get("lead") or {}).get("id") == CP else "STOP: lead is %s" % (e.get("lead") or {}).get("id"))
