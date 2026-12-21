import json, os, subprocess, sys, datetime
F = "data/scheduled/2026-12-21-southend-east-street-assault.json"
it = json.load(open(F))
ed = json.load(open("edition.json"))
if any(s.get("id") == it["id"] for s in ed.get("stories", [])):
    sys.exit("ALREADY LIVE")
t = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
it["time"] = t
it["headlineAt"] = t
json.dump({"items": [it]}, open("/tmp/southend-assault.json", "w"), ensure_ascii=False)
r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/southend-assault.json", "--desk", "owner", "--author", "The Seax"],
                   capture_output=True, text=True, env=dict(os.environ, SEAX_NO_BRIEFING="1"), timeout=900)
print(r.stdout[-1800:]); print(r.stderr[-800:], file=sys.stderr)
if "PUSHED" not in r.stdout:
    sys.exit("STOP: publish failed")
print("PUBLISHED", it["id"])
