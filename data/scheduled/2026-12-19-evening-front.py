"""Owner, 19 Dec 2026 17:28: "Refresh page for 1900 - recency plus Harlow Xmas video fun - rewrite headlines if needed."
Owner, 17:30: "No keep flu jab story as lead and then bring up a few new police stories then whatever you like plus harlow".
At 19:00 on Sat 19 Dec: EPUT flu jab story stays lead (held overnight); under it the newest police stories (any police
story published after 17:25 first, then Joanna Reynolds, South Woodham Ferrers crash, Alexander Smith), then Harlow
Alone, Great Dunmow mayor tribute, Waltham Abbey panther.
Held until 05:45 Sun so the morning lead job takes over."""
import json, os, subprocess, sys, datetime
n = datetime.datetime.now(datetime.timezone.utc)
if not ("202612191855" <= n.strftime("%Y%m%d%H%M") <= "202612192030"):
    sys.exit("outside 18:55-20:30 window, skipping")
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
ed = json.load(open("edition.json"))
LEAD = "eput-lowest-nhs-staff-flu-jab-uptake-england-27-per-cent"
if (ed.get("lead") or {}).get("id") == LEAD and str(ed["lead"].get("since", "")) >= "2026-12-19T18:50":
    sys.exit("done already")
HARLOW = "harlow-council-christmas-film-harlow-alone-home-alone-2026"
POLICE = ["colchester-joanna-reynolds-wanted-thefts-criminal-behaviour-order",
          "south-woodham-ferrers-inchbonnie-road-pedestrian-hurt-ford-focus-appeal",
          "halstead-alexander-smith-wanted-recall-prison"]
PICKS = POLICE + [HARLOW, "great-dunmow-mayor-carole-sullivan-dies-town-council-tribute",
                  "waltham-abbey-museum-roman-panther-fitting-permanent-display"]
live = {s["id"]: s for s in ed["stories"]}
drop = {d["id"] for d in ed.get("frontDrop") or []}
fresh = sorted([s for s in ed["stories"] if (s.get("time") or "") > "2026-12-19T17:25" and (s.get("weight") or 0) >= 6
                and s.get("kind") in ("police", "court") and s["id"] not in drop and s["id"] != LEAD and s["id"] not in PICKS],
               key=lambda s: s.get("time"), reverse=True)[:1]
pins = [s["id"] for s in fresh] + PICKS
pins = [i for i in pins if i in live][:6]
print("pins:", pins)
env = dict(os.environ, SEAX_NO_BRIEFING="1", FRONT_PIN=",".join(pins), PIN_UNTIL="2026-12-20T05:45:00Z")
r = subprocess.run(["python3", "tools/setlead.py", LEAD, "2026-12-20T05:45:00Z"], capture_output=True, text=True, env=env, timeout=900)
print(r.stdout[-700:], r.stderr[-300:])
