"""Owner-scheduled lead change: python3 tools/setlead.py STORY_ID OWNER_UNTIL_ISO
Makes STORY_ID the lead (held until OWNER_UNTIL_ISO), keeps the previous lead first under it."""
import json, os, subprocess, sys, datetime
ID, UNTIL = sys.argv[1], sys.argv[2]
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
ed = json.load(open("edition.json"))
live = next((x for x in ed["stories"] if x["id"] == ID), None)
if not live: sys.exit("STOP: story not live")
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
old = ed.get("lead") or {}
ed["lead"] = {"id": ID, "since": now, "headlineAt": now, "ownerUntil": UNTIL, "freshUrl": live["url"], "freshAt": live.get("time"),
              "history": [{"at": now, "id": ID, "headline": live["headline"]}] + (old.get("history") or [])[:30]}
_old_pins = [p for p in ed.get("frontPin") or [] if p.get("until", "") > now]
if os.environ.get("FRONT_PIN"):  # comma-separated ids to put first under the lead (owner order)
    ed["frontPin"] = [{"id": i, "until": os.environ.get("PIN_UNTIL", UNTIL)} for i in os.environ["FRONT_PIN"].split(",")]
    if os.environ.get("KEEP_PINS"):  # morning shelf: the owner's own pins still in force stay, after the new ones (1 Jan 2027)
        _have = {x["id"] for x in ed["frontPin"]} | {ID}; ed["frontPin"] += [x for x in _old_pins if x["id"] not in _have]
ed["ticker"] = [live["headline"]] + [t for t in ed.get("ticker", []) if t != live["headline"]][:14]
json.dump(ed, open("/tmp/lead-ed.json", "w"), ensure_ascii=False)
r = subprocess.run(["python3", "tools/publish.py", "--edition", "/tmp/lead-ed.json", "--base", base, "--author", "The Seax editor"],
                   capture_output=True, text=True, env=dict(os.environ, SEAX_NO_BRIEFING="1"))
print(r.stdout[-800:], r.stderr[-400:])
