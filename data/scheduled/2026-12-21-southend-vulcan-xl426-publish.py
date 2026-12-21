"""Publish the owner's Southend Vulcan XL426 anniversary story at 05:30 UK on 21 Dec 2026."""
import json, os, subprocess, sys
from datetime import datetime, timezone
F = "data/scheduled/2026-12-21-southend-vulcan-xl426.json"
s = json.load(open(F, encoding="utf-8"))
publish_at = datetime.fromisoformat(s["publishAt"].replace("Z","+00:00"))
if datetime.now(timezone.utc) < publish_at:
    sys.exit("NOT DUE")
ed = json.load(open("edition.json", encoding="utf-8"))
ids = {x.get("id") for k in ("stories","official","community","courts") for x in ed.get(k) or []}
for it in s["items"]:
    if it["id"] in ids:
        sys.exit("ALREADY LIVE")
    it["time"] = s["publishAt"]
    it["headlineAt"] = s["publishAt"]
json.dump({"items":s["items"]},open("/tmp/vulcan-xl426-items.json","w",encoding="utf-8"),ensure_ascii=False)
env = dict(os.environ, SEAX_NO_BRIEFING="1")
r = subprocess.run(["python3","tools/publish.py","--items","/tmp/vulcan-xl426-items.json","--desk","owner","--author","The Seax (owner)"],capture_output=True,text=True,env=env,timeout=900)
print(r.stdout[-2000:])
print(r.stderr[-1000:],file=sys.stderr)
if "PUSHED" not in r.stdout:
    sys.exit("STOP: publish failed")
