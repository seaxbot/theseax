"""Owner, Sun 13 Dec 2026 21:50-21:55. At 06:00 Mon 14 Dec:
- publish the Jamie Oliver / Barleylands story and the 'today' rewrite of the Coca-Cola truck story
- refresh the Scott Daniels / Cowley brothers story
- make the Coca-Cola truck story the lead until 12:00Z, with Oliver, Daniels and c2c pinned first under it until 13:00Z
Run from the repo root: python3 data/scheduled/2026-12-14-daniels/pin.py"""
import json, os, subprocess, sys, datetime

OLIVER = "billericay-barleylands-jamie-oliver-barn-owl-meet-and-greet"
DANIELS = "colchester-united-former-defender-scott-daniels-slams-cowley-brothers"
COKE = "southend-coca-cola-christmas-truck-waitrose-fossetts-way-monday"
C2C = "c2c-speed-restrictions-lifted-monday-sunday-buses-upminster-shoeburyness"
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def reset():
    subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
    subprocess.run(["git", "reset", "-q", "--hard", "origin/main"], check=True)

def publish(items, tag):
    json.dump({"items": items}, open(f"/tmp/{tag}.json", "w"), ensure_ascii=False)
    r = subprocess.run([sys.executable, "tools/publish.py", "--items", f"/tmp/{tag}.json", "--desk", "owner"], capture_output=True, text=True)
    print(tag, r.stdout[-1200:], r.stderr[-600:])
    if "PUSHED" not in r.stdout: print(f"ALERT: {tag} publish failed")

reset()
items = []
e = json.load(open("edition.json"))
if not any(x["id"] == OLIVER for x in e["stories"]):
    o = json.load(open("data/scheduled/2026-12-14-oliver.json"))["items"][0]
    o["time"] = o["freshAt"] = o["updated"] = o["headlineAt"] = now
    items.append(o)
c = json.load(open("data/scheduled/2026-12-14-coke.json"))["items"][0]
c["freshAt"] = c["updated"] = c["headlineAt"] = now
items.append(c)
d = next((x for x in e["stories"] if x["id"] == DANIELS), None)
if d:
    d = dict(d); d.pop("desk", None); d["section"] = "stories"; d["freshAt"] = now
    items.append(d)
publish(items, "morning")

reset()
e = json.load(open("edition.json"))
have = {x["id"] for x in e["stories"]}
pins = [i for i in (OLIVER, DANIELS, C2C) if i in have]
env = dict(os.environ, FRONT_PIN=",".join(pins), PIN_UNTIL="2026-12-14T13:00:00Z")
subprocess.run([sys.executable, "tools/setlead.py", COKE, "2026-12-14T12:00:00Z"], env=env)
reset()
e = json.load(open("edition.json"))
ok = (e.get("lead") or {}).get("id") == COKE and all(i in e.get("front", []) for i in pins)
print("PINNED" if ok else "STOP: check lead %s front %s" % ((e.get("lead") or {}).get("id"), e.get("front")))
