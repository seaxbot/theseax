"""Owner, 27 Dec 2026, 11:11: flood alerts lead 12:00 to 15:00, then business confidence. Old Leigh stays fifth.
Usage: python3 data/scheduled/2026-12-27-leads.py flood|business. Leaves the lead alone if a desk has put bigger news there."""
import json, os, subprocess, sys
SS = "saffron-walden-tops-streetsuss-best-places-to-live-essex-ranking-2026"
FL = "essex-coast-flood-alerts-high-tide-27-december-trees-down"
BU = "essex-east-england-business-confidence-lowest-uk-lloyds-december-2026"
TR = "essex-fallen-trees-debris-roads-fire-service-warning-27-december-2026"
OL = "old-leigh-thameside-mummers-boxing-day-play-dragon-crooked-billet-2026"
A1 = "basildon-a127-serious-crash-pound-lane-closed-boxing-day-police-appeal"
M1 = "m11-stansted-saffron-walden-j8-j9-multi-vehicle-crash-lanes-closed-boxing-day"
HA = "harlow-sumners-hull-grove-cordon-18-year-old-arrested-explosive-device-bail"
PLAN = {"flood": (FL, "2026-12-27T15:00:00Z", [TR, BU, SS, OL, A1, M1, HA]),
        "business": (BU, "2026-12-27T22:00:00Z", [SS, TR, A1, OL, M1, HA])}
new, until, pins = PLAN[sys.argv[1]]
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
cur = (json.load(open("edition.json")).get("lead") or {}).get("id")
if cur == new:
    print("LEAD OK already set"); sys.exit()
if cur not in (SS, FL, BU, TR, OL):
    print("LEAD OK left alone, a desk has set another lead:", cur); sys.exit()
r = subprocess.run(["python3", "tools/setlead.py", new, until], capture_output=True, text=True, env=dict(os.environ, FRONT_PIN=",".join(pins)))
print(r.stdout[-600:], r.stderr[-300:])
print("LEAD OK set" if "PUSHED" in r.stdout else "NOT SET, will try again")
