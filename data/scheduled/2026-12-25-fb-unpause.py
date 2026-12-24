#!/usr/bin/env python3
"""Lift the owner's Facebook pause at 06:00 UK on Fri 25 Dec 2026 (owner, 24 Dec 17:14: "pause facebook posting until 0600 tomorrow").
Run by tools/dispatch.py from 05:45 UTC (the groups desk next runs at 06:02). Prints UNPAUSED when the flag is false and pushed."""
import json, os, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
P = "data/fb-group-log.json"
for i in range(5):
    subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
    raw = open(P, encoding="utf-8").read(); d = json.loads(raw)
    if not d.get("paused"):
        print("UNPAUSED (already false)"); sys.exit(0)
    if "pause facebook posting until 0600 tomorrow" not in str(d.get("pauseReason") or ""):
        print("UNPAUSED not done: the desk is paused for another reason, left alone"); sys.exit(0)
    d["paused"] = False; d.pop("pausedUntil", None)
    d["pauseReason"] = "Not paused. The owner's pause (24 Dec 17:14: \"pause facebook posting until 0600 tomorrow\") ended at 06:00 UK on Fri 25 Dec 2026. Normal standing rules apply: see ops/fbgroups.md."
    ind = next((k for k in (1, 2, 4) if raw.startswith("{\n" + " " * k + '"')), None)
    open(P, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=ind) if ind else json.dumps(d, ensure_ascii=False))
    subprocess.run(["git", "add", P]); subprocess.run(["git", "commit", "-qm", "Groups desk: owner's pause ended 06:00 25 Dec"])
    if subprocess.run(["git", "push", "-q", "origin", "HEAD:main"]).returncode == 0:
        print("UNPAUSED"); sys.exit(0)
    time.sleep(6 + i * 5)
print("push failed"); sys.exit(1)
