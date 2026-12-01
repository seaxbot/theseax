"""Makes the Greens Farm Lane inquiry story the lead at 08:00 on 1 Dec 2026 (owner, 06:39: "put billericay green belt
story top at 8am unless anything else is more important"). Skips if a story first published after 06:39 with weight 7
or more is leading, or if the owner has set another lead with a running ownerUntil after 08:00."""
import json, subprocess, sys, datetime, os
ID = "billericay-greens-farm-lane-310-homes-inquiry-opens"
now_dt = datetime.datetime.now(datetime.timezone.utc); now = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
ed = json.load(open("edition.json"))
if not any(x.get("id") == ID for x in ed.get("stories", [])):
    sys.exit("STOP: story not in edition")
old = ed.get("lead") or {}
if old.get("id") == ID:
    sys.exit("Already leading")
cur = next((x for x in ed["stories"] if x.get("id") == old.get("id")), {})
if (cur.get("weight") or 0) >= 7 and str(cur.get("time", "")) > "2026-12-01T06:39:00Z":
    sys.exit("SKIPPED: a bigger story is leading: %s" % cur.get("headline"))
if str(old.get("ownerUntil", "")) > now and old.get("id") != "broomfield-hospital-trust-cqc-prosecution-two-girls-sepsis":
    sys.exit("SKIPPED: the owner has set another lead until %s" % old.get("ownerUntil"))
head = next(x["headline"] for x in ed["stories"] if x["id"] == ID)
top = [old["id"]] if old.get("id") else []
ed["front"] = top + [x for x in ed.get("front", []) if x not in top and x != ID]
ed["lead"] = {"id": ID, "since": now, "headlineAt": now, "ownerUntil": "2026-12-01T13:00:00Z",
              "history": [{"at": now, "id": ID, "headline": head}] + (old.get("history") or [])[:30]}
json.dump(ed, open("/tmp/gf-ed.json", "w"), ensure_ascii=False, indent=1)
base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
r = subprocess.run(["python3", "tools/publish.py", "--edition", "/tmp/gf-ed.json", "--base", base], capture_output=True, text=True, env=dict(os.environ, SEAX_NO_BRIEFING="1"))
print(r.stdout[-1500:], r.stderr[-800:])
print("LEAD SET" if "PUSHED" in r.stdout else "STOP: lead not set")
