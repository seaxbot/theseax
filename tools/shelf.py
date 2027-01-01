#!/usr/bin/env python3
"""The morning shelf (owner, 28 Dec 2026, 17:57): stories written the evening before, live at 05:30 UK time.

  python3 tools/shelf.py add FILE [--lead ID]   test the stories in a throwaway copy of the site, then shelve them.
        FILE is {"items": [story, ...]}, each with "section". A story that fails any publish check is not shelved.
  python3 tools/shelf.py list                   what is on the shelf for the next 05:30
  python3 tools/shelf.py drop ID                take one off
  python3 tools/shelf.py lead ID                choose the lead
  python3 tools/shelf.py publish                run by the dispatcher (data/schedule.json, "morning-shelf")

Shelf file: data/shelf/<UK date it goes live>.json. The repository is public: shelve only stories built from published
sources, never anything embargoed, held or alleged. After add, drop or lead, commit and push data/shelf.
"""
import json, os, re, shutil, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
UK = ZoneInfo("Europe/London"); now = datetime.now(timezone.utc); uk = now.astimezone(UK)
if os.environ.get("SHELF_TEST"): uk = datetime.fromisoformat(os.environ["SHELF_TEST"]).replace(tzinfo=UK); now = uk.astimezone(timezone.utc)   # rehearsals only
GO = uk.replace(hour=5, minute=30, second=0, microsecond=0)
Z = lambda d: d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
path = lambda d: f"data/shelf/{d:%Y-%m-%d}.json"
target = uk if uk < GO else uk + timedelta(days=1)
def load(p): return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"items": [], "lead": ""}
def save(p, d): json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def run(c, cwd=None, t=240): return subprocess.run(c, cwd=cwd, capture_output=True, text=True, timeout=t, env=dict(os.environ, SEAX_NO_BRIEFING="1"))

def quality(i):
    """House rules a shelved story must meet: nobody will be there at 05:30 to fix it."""
    sys.path.insert(0, "tools"); import repeats
    miss = [k for k in ("id", "section", "headline", "summary", "points", "body", "source", "url", "place", "areas", "weight") if not i.get(k)]
    if miss: return ["missing " + ", ".join(miss)]
    h, words, bad = i["headline"], len(" ".join(i["body"]).split()), []
    if not 45 <= len(h) <= 80: bad.append(f"headline is {len(h)} characters (45 to 80)")
    if len(i["summary"].split()) > 25: bad.append("summary over 25 words")
    if words < 200: bad.append(f"body is {words} words (200 or more)")
    if len(i.get("also") or []) < 2 or not i.get("researched"): bad.append("needs two sources in also and researched true")
    if "\u2014" in json.dumps(i, ensure_ascii=False): bad.append("em dash")
    if re.search(r"\b(yesterday|last night|this morning|tonight|tomorrow)\b", " ".join([h, i["summary"]] + i["body"]), re.I): bad.append("use the day and date: it will be read the next morning")
    if "riple-checked" not in str(i.get("researchNote")): bad.append("researchNote has no triple-checked line")
    return bad + [str(x) for x in repeats.body_problems(i) or []]

def trial(item):
    """Publish one story to a private copy, so a check that would refuse it at 05:30 refuses it now."""
    tmp = tempfile.mkdtemp()
    try:
        run(["git", "clone", "-q", "--bare", ROOT, tmp + "/o.git"]); run(["git", "-C", tmp + "/o.git", "branch", "-f", "main", "HEAD"])
        run(["git", "clone", "-q", "-b", "main", tmp + "/o.git", tmp + "/w"])
        json.dump({"items": [item]}, open(tmp + "/i.json", "w"), ensure_ascii=False)
        r = run([sys.executable, "tools/publish.py", "--items", tmp + "/i.json", "--desk", "fast"], cwd=tmp + "/w")
        out = r.stdout + r.stderr
        return "PUSHED" in out and "LEGAL HOLD" not in out, out[-900:]
    finally: shutil.rmtree(tmp, ignore_errors=True)

def live(): return {s["id"]: s for s in json.load(open("edition.json", encoding="utf-8"))["stories"]}

def publish():
    if uk < GO: return print("too early, waits for 05:30 UK time")
    p = path(uk)
    if not os.path.exists(p): return print("SHELF DONE: nothing on the shelf")
    if uk > GO + timedelta(hours=4): return print("SHELF DONE: too late in the morning, left for the newsroom")
    d = load(p); ok = []
    for it in d["items"]:
        if it["id"] in live(): ok.append(it["id"]); continue
        t = Z(datetime.now(timezone.utc)); f = tempfile.mktemp(suffix=".json")
        json.dump({"items": [dict(it, time=t, headlineAt=t)]}, open(f, "w"), ensure_ascii=False)
        r = run([sys.executable, "tools/publish.py", "--items", f, "--desk", "fast"]); out = r.stdout + r.stderr
        run(["git", "fetch", "-q", "origin", "main"]); run(["git", "reset", "-q", "--hard", "origin/main"])
        if it["id"] in live(): ok.append(it["id"])
        else: print("NOT PUBLISHED", it["id"], out[-400:])
    want = d.get("lead"); ed = json.load(open("edition.json", encoding="utf-8")); cur = ed.get("lead") or {}
    held = cur.get("ownerUntil") and datetime.fromisoformat(cur["ownerUntil"].replace("Z", "+00:00")) > datetime.now(timezone.utc) + timedelta(minutes=5)
    if want in live() and not held and cur.get("id") != want:
        pins = [i for i in ok if i != want] + [cur.get("id")]
        r = subprocess.run([sys.executable, "tools/setlead.py", want, Z(GO + timedelta(hours=3, minutes=30))], capture_output=True, text=True, env=dict(os.environ, KEEP_PINS="1", FRONT_PIN=",".join(x for x in pins if x)))
        print(r.stdout[-200:])
    print(f"SHELF DONE: {len(ok)} of {len(d['items'])} live")

if __name__ == "__main__":
    a = sys.argv[1:]; p = path(target)
    if a[:1] == ["publish"]: publish()
    elif a[:1] == ["list"]:
        d = load(p); print(f"Shelf for 05:30 on {target:%A %d %B}: {len(d['items'])}")
        for i in d["items"]: print(("LEAD  " if i["id"] == d.get("lead") else "      ") + i["id"] + " | " + i["headline"])
    elif a[:1] == ["add"] and len(a) > 1:
        d = load(p); bad = 0
        for it in json.load(open(a[1], encoding="utf-8"))["items"]:
            q = quality(it); good, out = (False, "; ".join(q)) if q else trial(it)
            if not good: bad += 1; print("REFUSED", it.get("id"), "\n" + out); continue
            d["items"] = [x for x in d["items"] if x["id"] != it["id"]] + [it]; print("SHELVED", it["id"])
        if "--lead" in a: d["lead"] = a[a.index("--lead") + 1]
        os.makedirs("data/shelf", exist_ok=True); save(p, d); sys.exit(1 if bad else 0)
    elif a[:1] in (["drop"], ["lead"]) and len(a) == 2:
        d = load(p)
        if a[1] not in {i["id"] for i in d["items"]}: sys.exit("not on the shelf")
        if a[0] == "drop": d["items"] = [i for i in d["items"] if i["id"] != a[1]]; d["lead"] = "" if d.get("lead") == a[1] else d.get("lead", "")
        else: d["lead"] = a[1]
        save(p, d); print("done")
    else: sys.exit(__doc__)
