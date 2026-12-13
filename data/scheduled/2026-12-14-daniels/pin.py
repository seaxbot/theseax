"""Owner, Sun 13 Dec 2026: at 06:00 Mon 14 Dec publish the Jamie Oliver / Barleylands story (21:52) and put it and the
Scott Daniels / Cowley brothers story (21:50) in the top stories. Run from the repo root:
python3 data/scheduled/2026-12-14-daniels/pin.py"""
import json, subprocess, sys, datetime

OLIVER = "billericay-barleylands-jamie-oliver-barn-owl-meet-and-greet"
DANIELS = "colchester-united-former-defender-scott-daniels-slams-cowley-brothers"
UNTIL = "2026-12-14T13:00:00Z"
GIT = ["git", "-c", "user.name=The Seax editor", "-c", "user.email=seaxbot@users.noreply.github.com"]
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def reset():
    subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
    subprocess.run(["git", "reset", "-q", "--hard", "origin/main"], check=True)

def publish(items, tag):
    json.dump({"items": items}, open(f"/tmp/{tag}.json", "w"), ensure_ascii=False)
    r = subprocess.run([sys.executable, "tools/publish.py", "--items", f"/tmp/{tag}.json", "--desk", "owner"], capture_output=True, text=True)
    print(r.stdout[-1200:], r.stderr[-600:])
    return "PUSHED" in r.stdout

reset()
e = json.load(open("edition.json"))
if not any(x["id"] == OLIVER for x in e["stories"]):
    o = json.load(open("data/scheduled/2026-12-14-oliver.json"))["items"][0]
    o["time"] = o["freshAt"] = o["updated"] = o["headlineAt"] = now
    if not publish([o], "oliver"):
        print("ALERT: Oliver story failed to publish")
    reset()
    e = json.load(open("edition.json"))

want = [i for i in (OLIVER, DANIELS) if any(x["id"] == i for x in e["stories"])]
pins = [p for p in (e.get("frontPin") or []) if isinstance(p, dict) and p.get("id") not in want and (p.get("until") or "") > now]
e["frontPin"] = [{"id": i, "until": UNTIL} for i in want] + pins
json.dump(e, open("edition.json", "w"), ensure_ascii=False, separators=(",", ":"))
subprocess.run(["git", "add", "edition.json"], check=True)
subprocess.run(GIT + ["commit", "-qm", "Oliver and Daniels stories into top stories (owner, 6am)"], check=True)
subprocess.run(["git", "-c", "push.negotiate=true", "push", "-q", "origin", "HEAD:main"], check=True)

d = next((x for x in e["stories"] if x["id"] == DANIELS), None)
if d:
    d.pop("desk", None); d["section"] = "stories"; d["freshAt"] = now
    publish([d], "daniels")
e = json.load(open("edition.json"))
print("PINNED" if all(i in e.get("front", []) for i in (OLIVER, DANIELS)) else "STOP: check front: %s" % e.get("front"))
