"""Owner, Sun 13 Dec 2026 21:50: move the Scott Daniels / Cowley brothers story into the top stories at 06:00 Mon 14 Dec.
Run from the repo root: python3 data/scheduled/2026-12-14-daniels/pin.py"""
import json, subprocess, sys, datetime

ID = "colchester-united-former-defender-scott-daniels-slams-cowley-brothers"
UNTIL = "2026-12-14T13:00:00Z"
GIT = ["git", "-c", "user.name=The Seax editor", "-c", "user.email=seaxbot@users.noreply.github.com"]
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
subprocess.run(["git", "reset", "-q", "--hard", "origin/main"], check=True)
e = json.load(open("edition.json"))
s = next((x for x in e["stories"] if x["id"] == ID), None)
if not s:
    sys.exit("STOP: story not in edition")
pins = [p for p in (e.get("frontPin") or []) if isinstance(p, dict) and p.get("id") != ID and (p.get("until") or "") > now]
e["frontPin"] = [{"id": ID, "until": UNTIL}] + pins
json.dump(e, open("edition.json", "w"), ensure_ascii=False, separators=(",", ":"))
subprocess.run(["git", "add", "edition.json"], check=True)
subprocess.run(GIT + ["commit", "-qm", "Scott Daniels story into top stories (owner, 6am)"], check=True)
subprocess.run(["git", "-c", "push.negotiate=true", "push", "-q", "origin", "HEAD:main"], check=True)

s.pop("desk", None); s["section"] = "stories"; s["freshAt"] = now
json.dump({"items": [s]}, open("/tmp/daniels-pin.json", "w"), ensure_ascii=False)
r = subprocess.run([sys.executable, "tools/publish.py", "--items", "/tmp/daniels-pin.json", "--desk", "owner"])
e = json.load(open("edition.json"))
print("PINNED" if r.returncode == 0 and ID in e.get("front", []) else "STOP: check front")
