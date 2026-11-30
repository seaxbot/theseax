#!/usr/bin/env python3
"""Owner, 30 Nov 2026 18:22: change the Broomfield lead headline at 22:00 for overnight. Keeps it as the lead."""
import json, subprocess, datetime, os, sys
ID = "broomfield-hospital-trust-cqc-prosecution-two-girls-sepsis"
NEW = "Broomfield trust in court this week over care of two girls who died of sepsis"
subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
subprocess.run(["git", "reset", "-q", "--hard", "origin/main"], check=True)
base = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
ed = json.load(open("edition.json"))
s = next((x for k in ("stories", "courts") for x in ed.get(k, []) if x.get("id") == ID), None)
if not s:
    sys.exit("ALERT: Broomfield story not found in edition.json")
if s["headline"] == NEW:
    print("ALREADY DONE"); sys.exit(0)
now = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
s["headline"] = NEW; s["headlineAt"] = now
L = ed.get("lead") or {}
if L.get("id") == ID:
    L["headlineAt"] = now
    L.setdefault("history", []).insert(0, {"at": now, "id": ID, "headline": NEW})
json.dump(ed, open("/tmp/ed-bf.json", "w"), ensure_ascii=False)
env = dict(os.environ, SEAX_NO_BRIEFING="1")
r = subprocess.run([sys.executable, "tools/publish.py", "--edition", "/tmp/ed-bf.json", "--base", base], env=env, capture_output=True, text=True)
print(r.stdout[-1500:], r.stderr[-800:])
print("DONE" if "PUSHED" in r.stdout else "STOP: publish failed")
