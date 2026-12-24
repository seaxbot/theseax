"""Owner, Thu 24 Dec 2026 14:06: The Seax's thank-you post to readers goes live at 00:01 on Fri 25 Dec 2026
as the lead (held until 12:00). Safe to run twice: publishes only if not live, sets the lead only if it is not the lead."""
import json, os, subprocess, sys, datetime
n = datetime.datetime.now(datetime.timezone.utc)
if not ("202612250001" <= n.strftime("%Y%m%d%H%M") <= "202612251200"):
    sys.exit("outside 00:01-12:00 Fri 25 Dec window, skipping")
F = "data/scheduled/2026-12-25-thank-you.json"
ID = "the-seax-thank-you-essex-46-days-since-launch-no-pop-ups"
env = dict(os.environ, SEAX_NO_BRIEFING="1")
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
ed = json.load(open("edition.json"))
if not any(s.get("id") == ID for s in ed.get("stories", [])):
    it = json.load(open(F))["items"][0]
    t = n.strftime("%Y-%m-%dT%H:%M:%SZ")
    it["time"] = t; it["headlineAt"] = t
    json.dump({"items": [it]}, open("/tmp/thank-you.json", "w"), ensure_ascii=False)
    r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/thank-you.json", "--desk", "owner", "--author", "The Seax",
                        "--dupes-ok", ID], capture_output=True, text=True, env=env, timeout=900)
    print(r.stdout[-1200:]); print(r.stderr[-600:], file=sys.stderr)
    if "PUSHED" not in r.stdout:
        sys.exit("STOP: publish failed")
    subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
    ed = json.load(open("edition.json"))
if (ed.get("lead") or {}).get("id") == ID:
    print("LEAD SET (already)"); sys.exit(0)
r = subprocess.run(["python3", "tools/setlead.py", ID, "2026-12-25T12:00:00Z"], capture_output=True, text=True, env=env, timeout=900)
print(r.stdout[-600:], r.stderr[-300:])
print("LEAD SET" if "PUSHED" in r.stdout else "STOP: lead not set")
