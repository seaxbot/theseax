"""Owner, Thu 31 Dec 2026 15:01: Happy New Year picture and story lead the site from 00:00 on Fri 1 Jan 2027 (held until 05:30: owner, 31 Dec 21:24, the Castle Hedingham hunt story leads from then).
Safe to run twice."""
import json, os, subprocess, sys, datetime
n = datetime.datetime.now(datetime.timezone.utc)
if not ("202701010000" <= n.strftime("%Y%m%d%H%M") < "202701010525"):
    sys.exit("outside 00:00-05:25 Fri 1 Jan window, skipping")
F = "data/scheduled/2027-01-01-happy-new-year.json"
ID = "happy-new-year-2027-from-the-seax-essex-dates-diary"
env = dict(os.environ, SEAX_NO_BRIEFING="1")
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
ed = json.load(open("edition.json"))
if not any(s.get("id") == ID for s in ed.get("stories", [])):
    it = json.load(open(F))["items"][0]
    t = n.strftime("%Y-%m-%dT%H:%M:%SZ")
    it["time"] = t; it["headlineAt"] = t
    json.dump({"items": [it]}, open("/tmp/happy-new-year.json", "w"), ensure_ascii=False)
    r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/happy-new-year.json", "--desk", "owner", "--author", "The Seax",
                        "--dupes-ok", ID], capture_output=True, text=True, env=env, timeout=900)
    print(r.stdout[-1200:]); print(r.stderr[-600:], file=sys.stderr)
    if "PUSHED" not in r.stdout:
        sys.exit("STOP: publish failed")
    subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
    ed = json.load(open("edition.json"))
if (ed.get("lead") or {}).get("id") == ID:
    print("LEAD SET (already)"); sys.exit(0)
r = subprocess.run(["python3", "tools/setlead.py", ID, "2027-01-01T05:30:00Z"], capture_output=True, text=True, env=env, timeout=900)
print(r.stdout[-600:], r.stderr[-300:])
print("LEAD SET" if "PUSHED" in r.stdout else "STOP: lead not set")
