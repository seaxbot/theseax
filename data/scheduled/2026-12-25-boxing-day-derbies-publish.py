"""Owner, Thu 24 Dec 2026 20:51: the Boxing Day Essex derbies story goes live from 05:30 on Fri 25 Dec 2026 and is
pinned high on the front page until kick-off on Boxing Day. Safe to run twice: publishes only if not live."""
import json, os, subprocess, sys, datetime
n = datetime.datetime.now(datetime.timezone.utc)
if not ("202612250530" <= n.strftime("%Y%m%d%H%M") <= "202612261400"):
    sys.exit("outside 05:30 Fri 25 Dec to 14:00 Sat 26 Dec window, skipping")
F = "data/scheduled/2026-12-25-boxing-day-derbies.json"
ID = "essex-boxing-day-derbies-southend-hornchurch-roots-hall-chelmsford-braintree"
PIN_UNTIL = "2026-12-26T15:00:00Z"
env = dict(os.environ, SEAX_NO_BRIEFING="1")
def sync():
    subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
sync()
ed = json.load(open("edition.json"))
if not any(s.get("id") == ID for s in ed.get("stories", [])):
    it = json.load(open(F))["items"][0]
    t = n.strftime("%Y-%m-%dT%H:%M:%SZ")
    it["time"] = t; it["headlineAt"] = t
    json.dump({"items": [it]}, open("/tmp/derbies.json", "w"), ensure_ascii=False)
    r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/derbies.json", "--desk", "owner", "--author", "The Seax",
                        "--dupes-ok", ID], capture_output=True, text=True, env=env, timeout=900)
    print(r.stdout[-1200:]); print(r.stderr[-600:], file=sys.stderr)
    if "PUSHED" not in r.stdout:
        sys.exit("STOP: publish failed")
    sync(); ed = json.load(open("edition.json"))
pins = [p for p in ed.get("frontPin") or [] if isinstance(p, dict)]
if not any(p.get("id") == ID for p in pins):
    base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    now = n.strftime("%Y-%m-%dT%H:%M:%SZ")
    ed["frontPin"] = [p for p in pins if str(p.get("until") or "") > now] + [{"id": ID, "until": PIN_UNTIL}]
    json.dump(ed, open("/tmp/derbies-ed.json", "w"), ensure_ascii=False)
    r = subprocess.run(["python3", "tools/publish.py", "--edition", "/tmp/derbies-ed.json", "--base", base, "--author", "The Seax editor"],
                       capture_output=True, text=True, env=env, timeout=900)
    print(r.stdout[-400:], r.stderr[-300:])
    if "PUSHED" not in r.stdout:
        print("STOP: story live but pin not set"); sys.exit(0)
print("DERBIES LIVE")
