#!/usr/bin/env python3
"""Keeps ops/fbgroups.md short so the hourly Facebook groups desk reads less (owner, 2 Jan 2027: condense usage).
Daily and free (rotate-fblog.yml). Moves to ops/fbgroups-archive.md: desk notes except the newest 3, and dated one-off
blocks (OWNER PUSH, OWNER SESSION, OWNER TIMING) once the latest date in their heading is 2 days old.
NEVER moved: headings with STANDING, RULE, STOP, KEEP or NEW GROUPS, and anything undated. Nothing is deleted."""
import re, sys
from datetime import date, timedelta
P, A = "ops/fbgroups.md", "ops/fbgroups-archive.md"
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
t = open(P, encoding="utf-8").read(); parts = re.split(r"(?m)^(?=# )", t)
notes = [i for i, p in enumerate(parts) if p.startswith("# GROUPS DESK NOTE")]
move = set(notes[:-3]); today = date.today()
for i, p in enumerate(parts):
    h = p.split("\n")[0]
    if not re.match(r"# OWNER (PUSH|SESSION|TIMING)", h) or re.search(r"STANDING|RULE|STOP|KEEP|NEW GROUPS", h): continue
    ds = []
    y = re.search(r"\b(20\d\d)\b", h); y = int(y.group(1)) if y else today.year
    for d, m in re.findall(r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)", h, re.I):
        try: ds.append(date(y, MON[m.title()], int(d)))
        except ValueError: pass
    if ds and max(ds) < today - timedelta(days=1): move.add(i)
if "--dry" in sys.argv: print([parts[i][:90] for i in sorted(move)]); sys.exit()
if move:
    open(A, "a", encoding="utf-8").write("\n" + "".join(parts[i] for i in sorted(move)))
    open(P, "w", encoding="utf-8").write("".join(p for i, p in enumerate(parts) if i not in move))
print(f"moved {len(move)} blocks; brief now {sum(len(p) for i, p in enumerate(parts) if i not in move):,} characters")
