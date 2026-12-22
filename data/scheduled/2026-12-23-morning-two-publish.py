"""Owner, Tue 22 Dec 2026 23:23: two stories go live from 05:30 on Wed 23 Dec 2026, with pictures, in the top six boxes:
the Chelmer Village homes for homeless people, and a second story held under embargo until 00:01 on 23 Dec.
Safe to run twice: publishes only what is not live, pins only if the two are not already in the top six."""
import json, os, subprocess, sys, datetime
n = datetime.datetime.now(datetime.timezone.utc)
if not ("202612230530" <= n.strftime("%Y%m%d%H%M") <= "202612231200"):
    sys.exit("outside 05:30-12:00 Wed 23 Dec window, skipping")
env = dict(os.environ, SEAX_NO_BRIEFING="1")
JOBS = [("data/scheduled/2026-12-23-chelmer-village-homes.json", "chelmer-village-dukes-lane-seven-homes-homeless-approved-parish-council-objected"),
        ("data/scheduled/2026-12-23-second-story.json", None)]
def sync():
    subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
    return json.load(open("edition.json"))
ed = sync()
live = {s.get("id") for s in ed.get("stories", [])}
t = n.strftime("%Y-%m-%dT%H:%M:%SZ")
todo, ids = [], []
for f, i in JOBS:
    if not os.path.exists(f):
        print("STOP: missing", f); continue
    items = json.load(open(f))["items"]
    i = i or items[0]["id"]
    ids.append(i)
    if i in live:
        continue
    for x in items:
        if x["id"] == i:
            x["time"] = t; x["headlineAt"] = t
    todo += items
if todo:
    json.dump({"items": todo}, open("/tmp/morning-two.json", "w"), ensure_ascii=False)
    r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/morning-two.json", "--desk", "owner", "--author", "The Seax",
                        "--dupes-ok", ",".join(ids)], capture_output=True, text=True, env=env, timeout=900)
    print(r.stdout[-1500:]); print(r.stderr[-600:], file=sys.stderr)
    if "PUSHED" not in r.stdout:
        sys.exit("STOP: publish failed")
    ed = sync()
    live = {s.get("id") for s in ed.get("stories", [])}
ok = [i for i in ids if i in live]
if not all(i in (ed.get("front") or [])[:6] for i in ok):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    keep = [p for p in ed.get("frontPin") or [] if isinstance(p, dict) and p.get("id") not in ok and str(p.get("until", "")) > now]
    ed["frontPin"] = [{"id": i, "until": "2026-12-23T12:00:00Z"} for i in ok] + keep
    json.dump(ed, open("/tmp/morning-two-edition.json", "w"), ensure_ascii=False)
    base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(["python3", "tools/publish.py", "--edition", "/tmp/morning-two-edition.json", "--base", base, "--author", "The Seax editor"],
                       capture_output=True, text=True, env=env, timeout=900)
    print(r.stdout[-600:], r.stderr[-300:])
    ed = sync()
done = len(ok) == len(JOBS) and all(i in (ed.get("front") or [])[:6] for i in ok)
print("ALL LIVE AND PINNED" if done else "STOP: not all live and pinned yet: live %s, front %s" % (ok, (ed.get("front") or [])[:6]))
