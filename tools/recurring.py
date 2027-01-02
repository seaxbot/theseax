#!/usr/bin/env python3
"""Starts the workflows in data/recurring.json at their UK times. Run by the dispatcher every 10 minutes. A slot is done
once that workflow has any run started by hand or by this script since the slot began, so nothing runs twice."""
import json, subprocess, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
UK = ZoneInfo("Europe/London")
now = datetime.now(UK); dry = "--dry" in sys.argv
for j in json.load(open("data/recurring.json"))["jobs"]:
    if now.weekday() not in j["days"]: continue
    for t in j["times"]:
        h, m = map(int, t.split(":"))
        slot = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if not slot <= now <= slot + timedelta(minutes=j["late"]): continue
        since = slot.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        r = subprocess.run(["gh", "api", f"repos/seaxbot/theseax/actions/workflows/{j['workflow']}/runs?event=workflow_dispatch&per_page=1&created=>={since}", "--jq", ".total_count"], capture_output=True, text=True)
        if r.returncode or r.stdout.strip() != "0": print(j["workflow"], t, "already started or not readable", r.stderr[:120]); continue
        if dry: print("would start", j["workflow"], t); continue
        cmd = ["gh", "workflow", "run", j["workflow"], "--repo", "seaxbot/theseax"]
        for k, v in j["inputs"].items(): cmd += ["-f", f"{k}={v}"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        print("started" if r.returncode == 0 else "FAILED", j["workflow"], t, r.stderr[:200])
