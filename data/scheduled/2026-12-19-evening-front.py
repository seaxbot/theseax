"""Owner, 19 Dec 2026 17:28: "Refresh page for 1900 - recency plus Harlow Xmas video fun - rewrite headlines if needed."
At 19:00 on Sat 19 Dec: Great Dunmow mayor tribute leads; Harlow Alone film first under it, then any newer stories
(weight 6+, published after 17:25, not dropped, not the lead) newest first, then the owner-approved evening picks.
Held until 05:45 Sun so the morning lead job takes over."""
import json, os, subprocess, sys, datetime
n = datetime.datetime.now(datetime.timezone.utc)
if not ("202612191855" <= n.strftime("%Y%m%d%H%M") <= "202612192030"):
    sys.exit("outside 18:55-20:30 window, skipping")
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
ed = json.load(open("edition.json"))
LEAD = "great-dunmow-mayor-carole-sullivan-dies-town-council-tribute"
if (ed.get("lead") or {}).get("id") == LEAD and str(ed["lead"].get("since", "")) >= "2026-12-19T18:50":
    sys.exit("done already")
HARLOW = "harlow-council-christmas-film-harlow-alone-home-alone-2026"
PICKS = ["eput-lowest-nhs-staff-flu-jab-uptake-england-27-per-cent",
         "south-woodham-ferrers-inchbonnie-road-pedestrian-hurt-ford-focus-appeal",
         "colchester-joanna-reynolds-wanted-thefts-criminal-behaviour-order",
         "waltham-abbey-museum-roman-panther-fitting-permanent-display",
         "essex-dementia-strategy-2027-2032-cabinet-approves-32300-by-2030"]
live = {s["id"]: s for s in ed["stories"]}
drop = {d["id"] for d in ed.get("frontDrop") or []}
fresh = sorted([s for s in ed["stories"] if (s.get("time") or "") > "2026-12-19T17:25" and (s.get("weight") or 0) >= 6
                and s["id"] not in drop and s["id"] not in (LEAD, HARLOW) and s["id"] not in PICKS],
               key=lambda s: s.get("time"), reverse=True)[:2]
pins = [HARLOW] + [s["id"] for s in fresh] + PICKS
pins = [i for i in pins if i in live][:6]
print("pins:", pins)
env = dict(os.environ, SEAX_NO_BRIEFING="1", FRONT_PIN=",".join(pins), PIN_UNTIL="2026-12-20T05:45:00Z")
r = subprocess.run(["python3", "tools/setlead.py", LEAD, "2026-12-20T05:45:00Z"], capture_output=True, text=True, env=env, timeout=900)
print(r.stdout[-700:], r.stderr[-300:])
