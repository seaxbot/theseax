"""Owner, 30 Nov 2026 19:07: rework the Basildon gas and air story to top on Marie Goldman MP's Broomfield concerns,
go live fresh at 07:00 on Tue 1 Dec, first slot under the lead. Run from the checkout root."""
import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-01-goldman-entonox.json"
s = json.load(open(F)); it = s["items"][0]; ID = it["id"]
env = dict(os.environ, SEAX_NO_BRIEFING="1")
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=600)
    print(r.stdout[-1500:]); print(r.stderr[-800:], file=sys.stderr); return r
# Picture swap at publish time (owner: "pic of Marie Goldman" from 07:00): put her portrait entry first so it wins
# over the older Basildon Hospital entry pinned to this story id.
P = json.load(open("data/portraits.json"))
gi = next((i for i, e in enumerate(P) if "marie-goldman-mp-wide" in e.get("wide", "")), None)
if gi is None: sys.exit("ALERT: Marie Goldman picture entry missing")
if gi != 0:
    P.insert(0, P.pop(gi))
    for e in P[1:]:
        if ID in (e.get("ids") or []): e["ids"] = [x for x in e["ids"] if x != ID]
    json.dump(P, open("data/portraits.json", "w"), ensure_ascii=False, indent=1)
    subprocess.run(["git", "add", "data/portraits.json"])
    subprocess.run(["git", "-c", "user.name=The Seax", "-c", "user.email=theseaxessex@gmail.com", "commit", "-q", "-m", "Marie Goldman picture for the gas and air story (owner, scheduled 07:00)"])
    for _ in range(3):
        if subprocess.run(["git", "pull", "-q", "--rebase", "origin", "main"]).returncode == 0 and subprocess.run(["git", "push", "-q", "origin", "HEAD:main"]).returncode == 0: break
    else: sys.exit("STOP: picture push failed")
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
ed = json.load(open("edition.json"))
live = next((x for k in ("stories", "courts", "official") for x in ed.get(k, []) if x.get("id") == ID), None)
if not live or live.get("headline") != it["headline"]:
    it["time"] = now; it["headlineAt"] = now; it["updated"] = now
    json.dump({"items": [it]}, open("/tmp/goldman-items.json", "w"), ensure_ascii=False)
    r = run(["python3", "tools/publish.py", "--items", "/tmp/goldman-items.json", "--desk", "owner"])
    if "PUSHED" not in r.stdout: sys.exit("STOP: publish failed")
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
ed = json.load(open("edition.json"))
live = next((x for x in ed.get("stories", []) if x["id"] == ID), None)
if not live:
    c = next((x for x in ed.get("courts", []) if x["id"] == ID), None)
    if not c: sys.exit("STOP: story not in edition after publish")
    ed["courts"] = [x for x in ed["courts"] if x["id"] != ID]; c.pop("section", None); ed["stories"].insert(0, c); live = c
if len(live.get("body") or []) != len(it["body"]):
    print("ALERT: the published story was shortened (%d of %d paragraphs). Tell the owner." % (len(live.get("body") or []), len(it["body"])))
if (ed.get("front") or [None])[0] == ID and live in ed["stories"]: sys.exit("PUBLISHED, FRONT SET (already)")
ed["front"] = [ID] + [x for x in ed.get("front", []) if x != ID]
json.dump(ed, open("/tmp/goldman-ed.json", "w"), ensure_ascii=False, indent=1)
r = run(["python3", "tools/publish.py", "--edition", "/tmp/goldman-ed.json", "--base", base])
print("PUBLISHED, FRONT SET" if "PUSHED" in r.stdout else "STOP: front slot not set")
