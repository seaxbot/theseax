#!/usr/bin/env python3
"""Prints only the newsroom desks due at this run, from ops/newsroom-timed.md, so a run never reads the rest
(owner, 2 Jan 2027: condense usage).   python3 tools/brief.py [HH:MM UK]   (default: the run nearest to now)"""
import re, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
RUNS = ["06:15", "09:35", "12:35", "15:35", "18:35", "21:35"]
DUE = {"2h.": ["12:35", "18:35"], "2k.": ["12:35", "15:35", "18:35"], "2k-FOI.": ["15:35"], "2k-PLAN.": ["09:35", "15:35"],
       "2i-ESW.": ["06:15", "12:35"], "2i-M999.": ["06:15", "12:35", "18:35"]}
now = datetime.now(ZoneInfo("Europe/London"))
mins = lambda s: int(s[:2]) * 60 + int(s[3:])
run = sys.argv[1] if len(sys.argv) > 1 else min(RUNS, key=lambda r: abs(mins(r) - now.hour * 60 - now.minute))
WEEKLY = {(0, "06:15"), (3, "12:35"), (4, "12:35"), (4, "15:35"), (6, "18:35")}   # Monday is 0
out = []
for p in re.split(r"(?m)^(?=### )", open("ops/newsroom-timed.md", encoding="utf-8").read())[1:]:
    k = p.split()[1]
    if k == "2l.": ok = (now.weekday(), run) in WEEKLY
    elif k == "2m.": ok = now.weekday() == 1 and now.day <= 7 and run == "12:35"
    else: ok = run in DUE.get(k, RUNS)   # a desk with no times listed is always shown
    if ok: out.append(p.rstrip())
print(f"DESKS DUE AT THE {run} RUN: {len(out)}\n\n" + "\n\n".join(out) if out else f"No timed desks are due at the {run} run.")
