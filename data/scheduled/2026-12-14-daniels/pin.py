"""Owner, Sun 13 Dec 2026 21:50-21:55. At 06:00 Mon 14 Dec:
- publish the Jamie Oliver / Barleylands story and the 'today' rewrite of the Coca-Cola truck story
- refresh the Scott Daniels / Cowley brothers story
- pin Coca-Cola, Oliver, Daniels and c2c first under the lead until 13:00Z (Coca-Cola must NOT be the lead)
Run from the repo root: python3 data/scheduled/2026-12-14-daniels/pin.py"""
import json, os, subprocess, sys, datetime

OLIVER = "billericay-barleylands-jamie-oliver-barn-owl-meet-and-greet"
DANIELS = "colchester-united-former-defender-scott-daniels-slams-cowley-brothers"
COKE = "southend-coca-cola-christmas-truck-waitrose-fossetts-way-monday"
CP = "castle-point-green-belt-vote-special-council-castle-point-plan-14-december"
C2C = "c2c-speed-restrictions-lifted-monday-sunday-buses-upminster-shoeburyness"
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def reset():
    subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
    subprocess.run(["git", "reset", "-q", "--hard", "origin/main"], check=True)

def publish(items, tag):
    json.dump({"items": items}, open(f"/tmp/{tag}.json", "w"), ensure_ascii=False)
    r = subprocess.run([sys.executable, "tools/publish.py", "--items", f"/tmp/{tag}.json", "--desk", "owner", "--dupes-ok", CP], capture_output=True, text=True)
    print(tag, r.stdout[-1200:], r.stderr[-600:])
    if "PUSHED" not in r.stdout: print(f"ALERT: {tag} publish failed")

reset()
items = []
e = json.load(open("edition.json"))
if not any(x["id"] == OLIVER for x in e["stories"]):
    o = json.load(open("data/scheduled/2026-12-14-oliver.json"))["items"][0]
    o["time"] = o["freshAt"] = o["updated"] = o["headlineAt"] = now
    items.append(o)
if not any(x["id"] == CP for x in e["stories"]):
    cp = json.load(open("data/scheduled/2026-12-14-castle-point.json"))["items"][0]
    cp["time"] = cp["freshAt"] = cp["updated"] = cp["headlineAt"] = now
    items.append(cp)
c = json.load(open("data/scheduled/2026-12-14-coke.json"))["items"][0]
c["freshAt"] = c["updated"] = c["headlineAt"] = now
items.append(c)
publish(items, "morning")

# Owner 13 Dec 22:00: Coca-Cola is NOT the lead (not news). Pin it high under the lead instead; the lead is picked
# by the 6am editor from real news.
reset()
e = json.load(open("edition.json"))
have = {x["id"] for x in e["stories"]}
want = [i for i in (COKE, OLIVER, DANIELS, C2C) if i in have]
keep = [p for p in (e.get("frontPin") or []) if isinstance(p, dict) and p.get("id") not in want and (p.get("until") or "") > now]
e["frontPin"] = [{"id": i, "until": "2026-12-14T13:00:00Z"} for i in want] + keep
json.dump(e, open("edition.json", "w"), ensure_ascii=False, separators=(",", ":"))
subprocess.run(["git", "add", "edition.json"], check=True)
subprocess.run(["git", "-c", "user.name=The Seax editor", "-c", "user.email=seaxbot@users.noreply.github.com", "commit", "-qm", "Morning pins: Coke, Oliver, Daniels, c2c (owner)"], check=True)
subprocess.run(["git", "-c", "push.negotiate=true", "push", "-q", "origin", "HEAD:main"], check=True)
d = next((x for x in e["stories"] if x["id"] == DANIELS), None)
if d:
    d = dict(d); d.pop("desk", None); d["section"] = "stories"; d["freshAt"] = now
    publish([d], "daniels")
# Owner 13 Dec 22:02: Castle Point Green Belt vote is the 06:00 lead.
reset()
e = json.load(open("edition.json"))
if any(x["id"] == CP for x in e["stories"]):
    env = dict(os.environ, FRONT_PIN=",".join(want), PIN_UNTIL="2026-12-14T13:00:00Z")
    subprocess.run([sys.executable, "tools/setlead.py", CP, "2026-12-14T17:00:00Z"], env=env)
else:
    print("ALERT: Castle Point story missing, lead not set")
reset()
e = json.load(open("edition.json"))
lead = (e.get("lead") or {}).get("id")
ok = lead == CP and all(i in e.get("front", []) or i == lead for i in want)
print("PINNED" if ok else "STOP: check lead %s front %s" % (lead, e.get("front")))
