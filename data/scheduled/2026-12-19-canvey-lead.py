"""Owner, 18 Dec 2026 22:29: "Think Canvey could lead at 0555 - saying updated 0554". At 05:54 on Sat 19 Dec this
republishes the Canvey story with a refreshed headline (so it shows updated 05:54) and makes it the lead until 07:30."""
import json, os, subprocess, sys, datetime
ID = "ct-canvey-eight-charged-drugs-investigation-romford-202612"
n = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d%H%M")
if not ("202612190550" <= n <= "202612190715"):
    sys.exit("outside 05:50-07:15 window, skipping")
ed = json.load(open("edition.json"))
if (ed.get("lead") or {}).get("id") == ID and str(ed["lead"].get("since", "")).startswith("2026-12-19"):
    sys.exit("already lead")
env = dict(os.environ, SEAX_NO_BRIEFING="1")
r = subprocess.run(["python3", "tools/publish.py", "--items", "data/scheduled/2026-12-19-canvey-lead.json", "--desk", "owner",
                    "--author", "The Seax", "--dupes-ok", ID], capture_output=True, text=True, env=env, timeout=900)
print(r.stdout[-800:], r.stderr[-300:])
r = subprocess.run(["python3", "tools/setlead.py", ID, "2026-12-19T07:30:00Z"], capture_output=True, text=True, env=env)
print(r.stdout[-600:], r.stderr[-300:])
