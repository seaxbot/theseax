#!/usr/bin/env python3
"""Turns the gap desk's encrypted findings into one email for the owner. The inbox desk runs it; the key is only in that
task's private prompt. Never commit its output: drafts are unapproved and this repository is public.
  python3 tools/gapmail.py KEYFILE OUT.html     prints SUBJECT and the ids, or NOTHING
  python3 tools/gapmail.py --sent               records what was just emailed (commit data/gap-mailed.json)"""
import html, json, os, re, subprocess, sys, tempfile
from datetime import datetime, timezone, timedelta
M = "data/gap-mailed.json"; PEND = "/tmp/gap-pending.json"
mailed = json.load(open(M)) if os.path.exists(M) else []
if sys.argv[1] == "--sent":
    json.dump((mailed + json.load(open(PEND)))[-120:], open(M, "w")); print("recorded"); sys.exit()
d = tempfile.mkdtemp()
subprocess.run(["git", "clone", "-q", "--depth", "1", "-b", "gap-data", "https://github.com/seaxbot/theseax", d], check=True)
files = [f for f in sorted(os.listdir(d)) if re.fullmatch(r"findings-\d{8}-\d{4}\.pem", f) and f not in mailed]
drafts, leads = {}, {}
for f in files:
    r = subprocess.run(["openssl", "cms", "-decrypt", "-binary", "-inform", "PEM", "-in", f"{d}/{f}", "-inkey", sys.argv[1]], capture_output=True)
    if r.returncode: print("could not open", f); continue
    x = json.loads(r.stdout)
    for g in x["drafts"]: drafts[(g.get("story") or {}).get("id") or g["event"]] = g
    for g in x["leads"]: leads[g["event"]] = g
live = {s.get("id") for k in ("stories", "courts", "community", "official") for s in json.load(open("edition.json")).get(k) or [] if isinstance(s, dict)}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gapsame
ed = json.load(open("edition.json"))
drafts = {k: v for k, v in drafts.items() if k not in live and not (gapsame.same(v.get("story") or {}, ed) or (0, 0, False))[2]}
json.dump(files, open(PEND, "w"))
e = lambda s: html.escape(str(s or ""))
a = lambda s: f'<a href="{e(s.get("url"))}">{e(s.get("name") or s.get("url"))}</a>' if str(s.get("url") or "").startswith("http") else e(s.get("name"))
if not drafts and not leads: print("NOTHING", len(files)); sys.exit()
o = ["<p>Stories other outlets have that The Seax does not. Nothing here has been published.</p>"]
for n, g in enumerate(drafts.values(), 1):
    s = g["story"]
    o.append(f"<hr><p><b>DRAFT {n}: {e(s['headline'])}</b><br>{e(s['summary'])}</p>")
    if g["problems"]: o.append("<p><b>Look at this first:</b> " + e("; ".join(g["problems"])) + "</p>")
    o.append(f"<p><b>Why it stands up:</b> {e(g.get('why'))}<br><b>Sources:</b> " + "; ".join(a(x) + (" (official)" if x.get("official") else "") + ": " + e(x.get("confirms")) for x in g.get("sources") or []) + f"<br><b>Seen in:</b> {e(', '.join(g['seenIn']))}</p>")
    if s.get("points"): o.append("<ul>" + "".join(f"<li>{e(p)}</li>" for p in s["points"]) + "</ul>")
    o += [f"<p><b>{e(p[3:])}</b></p>" if str(p).startswith("## ") else f"<p>{e(p)}</p>" for p in s["body"]]
if leads:
    top = sorted(leads.values(), key=lambda g: -(g.get("score") or 0))[:12]
    o.append("<hr><p><b>Leads that do not stand up yet</b></p><ul>" + "".join(f"<li><b>{e(g['event'])}</b> ({e(', '.join(g['seenIn']))}). {e(g.get('why'))} Who could confirm it: {e(g.get('check'))}.</li>" for g in top) + "</ul>")
if drafts: o.append("<p>To publish one, tell Claude which draft number and headline.</p>")
o.append("<p>The Seax</p>")
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(o))
print(f"SUBJECT: Gap desk: {len(drafts)} draft{'s' if len(drafts) != 1 else ''}, {len(leads)} lead{'s' if len(leads) != 1 else ''}")
