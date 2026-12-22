"""Owner, Tue 22 Dec 2026 11:31: the Bishop of Chelmsford's New Year message goes live at 00:01 on Thu 31 Dec 2026
as the lead (held until 08:00). Safe to run twice: publishes only if not live, sets the lead only if it is not the lead."""
import json, os, subprocess, sys, datetime
n = datetime.datetime.now(datetime.timezone.utc)
if not ("202612310001" <= n.strftime("%Y%m%d%H%M") <= "202612311200"):
    sys.exit("outside 00:01-12:00 Thu 31 Dec window, skipping")
F = "data/scheduled/2026-12-31-bishop-new-year.json"
ID = "chelmsford-bishop-guli-new-year-message-2027-sorry-forgive"
env = dict(os.environ, SEAX_NO_BRIEFING="1")
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
ed = json.load(open("edition.json"))
if not any(s.get("id") == ID for s in ed.get("stories", [])):
    it = json.load(open(F))["items"][0]
    t = n.strftime("%Y-%m-%dT%H:%M:%SZ")
    it["time"] = t; it["headlineAt"] = t
    json.dump({"items": [it]}, open("/tmp/bishop-new-year.json", "w"), ensure_ascii=False)
    r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/bishop-new-year.json", "--desk", "owner", "--author", "The Seax",
                        "--dupes-ok", ID], capture_output=True, text=True, env=env, timeout=900)
    print(r.stdout[-1200:]); print(r.stderr[-600:], file=sys.stderr)
    if "PUSHED" not in r.stdout:
        sys.exit("STOP: publish failed")
    subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
    ed = json.load(open("edition.json"))
if (ed.get("lead") or {}).get("id") == ID:
    print("LEAD SET (already)"); sys.exit(0)
r = subprocess.run(["python3", "tools/setlead.py", ID, "2026-12-31T08:00:00Z"], capture_output=True, text=True, env=env, timeout=900)
print(r.stdout[-600:], r.stderr[-300:])
print("LEAD SET" if "PUSHED" in r.stdout else "STOP: lead not set")
