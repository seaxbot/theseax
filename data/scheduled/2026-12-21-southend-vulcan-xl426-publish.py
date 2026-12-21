"""Publish the owner's Southend Local Plan deadline update and Vulcan anniversary story at 05:30 UK on 21 Dec 2026."""
import json, os, subprocess, sys
from datetime import datetime, timezone

F = "data/scheduled/2026-12-21-southend-vulcan-xl426.json"
s = json.load(open(F, encoding="utf-8"))
publish_at = datetime.fromisoformat(s["publishAt"].replace("Z", "+00:00"))
if datetime.now(timezone.utc) < publish_at:
    sys.exit("NOT DUE")

# Pin the deadline story as the morning lead before merging the scheduled updates.
ed = json.load(open("edition.json", encoding="utf-8"))
lead_id = "southend-local-plan-last-day-comment-5pm-21-december-preview"
story = next((x for x in ed.get("stories", []) if x.get("id") == lead_id), None)
if not story:
    sys.exit("STOP: existing Southend Local Plan story is missing from edition")
old = ed.get("lead") or {}
if old.get("id") != lead_id or old.get("since") != s["publishAt"]:
    history = list(old.get("history") or [])
    history.insert(0, {"at": s["publishAt"], "id": lead_id, "headline": "Southend Local Plan: deadline to have your say is today at 5pm"})
    ed["lead"] = {
        "id": lead_id,
        "since": s["publishAt"],
        "headlineAt": s["publishAt"],
        "ownerUntil": "2026-12-21T08:00:00Z",
        "history": history[:30]
    }
    json.dump(ed, open("edition.json", "w", encoding="utf-8"), ensure_ascii=False)
    subprocess.run(["git", "config", "user.name", "The Seax scheduler"], check=True)
    subprocess.run(["git", "config", "user.email", "seaxbot@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", "edition.json"], check=True)
    subprocess.run(["git", "commit", "-m", "Pin Southend Local Plan deadline as morning lead"], check=True)
    pushed = False
    for _ in range(4):
        if subprocess.run(["git", "push", "origin", "HEAD:main"]).returncode == 0:
            pushed = True
            break
        subprocess.run(["git", "pull", "--rebase", "origin", "main"], check=True)
    if not pushed:
        sys.exit("STOP: could not push morning lead pin")
else:
    print("Morning lead pin already present; continuing with publication.")

for it in s["items"]:
    it["time"] = s["publishAt"]
    it["followUp"] = True
    it["headlineAt"] = s["publishAt"]
json.dump({"items": s["items"]}, open("/tmp/southend-morning-items.json", "w", encoding="utf-8"), ensure_ascii=False)
env = dict(os.environ, SEAX_NO_BRIEFING="1")
r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/southend-morning-items.json", "--desk", "owner", "--author", "The Seax (owner)"], capture_output=True, text=True, env=env, timeout=900)
print(r.stdout[-3000:])
print(r.stderr[-1500:], file=sys.stderr)
if "PUSHED" not in r.stdout:
    sys.exit("STOP: scheduled stories did not publish")
