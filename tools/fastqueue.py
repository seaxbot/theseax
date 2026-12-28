#!/usr/bin/env python3
"""Fast desk queue: new items from trusted sources that the site has not used yet. No AI, no web requests.

  python3 tools/fastqueue.py list FEED_DATA_DIR          print the queue ("QUEUE EMPTY" if nothing to do)
  python3 tools/fastqueue.py police URL [URL ...]        print the Essex Police articles not yet used or dealt with
  python3 tools/fastqueue.py done ID [ID ...]            mark items as dealt with (published, covered or not news)

FEED_DATA_DIR is a clone of the feed-data branch. State: data/fast-seen.json, {item id: UTC time}.
"""
import json, os, re, sys
from datetime import datetime, timedelta, timezone
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEN = os.path.join(ROOT, "data", "fast-seen.json")
HOURS = 30     # how far back an item may have been first seen
now = datetime.now(timezone.utc)

def load(p, d):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return d
def when(s):
    try: return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError: return None
def norm(u):
    return re.sub(r"^(www|m)\.", "", re.sub(r"^https?://", "", str(u)).split("?")[0].split("#")[0].rstrip("/").lower())

def used():
    out = set()
    ed = load(os.path.join(ROOT, "edition.json"), {})
    for k in ("stories", "official", "courts", "community"):
        for s in ed.get(k) or []:
            if isinstance(s, dict): out |= {norm(x) for x in [s.get("url")] + [a.get("url") for a in s.get("also") or []] if x}
    for v in load(os.path.join(ROOT, "data", "archive.json"), {}).values():
        if isinstance(v, dict): out |= {norm(x) for x in v.get("src") or []}
    return out

STOP = set("about after again ahead against council councils district borough essex police people local residents christmas community plans plan year years week that this with from have been will more than their they what when where which over into your first news update says said latest december january monday tuesday wednesday thursday friday saturday sunday launches launch across announces".split())
def words(s):
    return {re.sub(r"s$", "", w) for w in re.findall(r"[a-z0-9.]{4,}", str(s).lower().replace("\u2019", "'")) if w not in STOP}

def maybe_covered(i, stories):
    """Up to 2 earlier stories sharing distinctive words with the item's title: a hint to check, never a verdict."""
    a = words(i.get("title")); hits = []
    for sid, w in stories:
        n = len(a & w)
        if n >= 3 or (n == 2 and len(a) <= 4): hits.append((n, sid))
    return [s for _, s in sorted(hits, reverse=True)[:2]]

def queue(feed_dir):
    t = json.load(open(os.path.join(ROOT, "data", "trusted-sources.json"), encoding="utf-8"))
    items = load(os.path.join(feed_dir, "items.json"), {}).get("items") or {}
    seen, u, out = load(SEEN, {}), used(), []
    for i in items.values():
        n = i.get("source", "")
        if n in t["never"] or i["id"] in seen or norm(i.get("url")) in u: continue
        if n in t["outlets"]: kind = "OUTLET"
        elif i.get("group") in t["officialGroups"] or n in t["officialNames"] or any(n.startswith(p) for p in t["officialPrefixes"]): kind = "OFFICIAL"
        else: continue
        at = when(i.get("at")); pub = when(i.get("time"))
        if (at and now - at > timedelta(hours=HOURS)) or (pub and now - pub > timedelta(hours=48)): continue
        out.append((kind, at or now, i))
    return sorted(out, key=lambda x: (x[0] != "OFFICIAL", -x[1].timestamp()))

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "done":
        s = load(SEEN, {}); cut = (now - timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
        s = {k: v for k, v in s.items() if v > cut}
        s.update({k: now.strftime("%Y-%m-%dT%H:%M:%SZ") for k in sys.argv[2:]})
        json.dump(s, open(SEEN, "w"), indent=0, sort_keys=True); print("marked", len(sys.argv) - 2)
    elif len(sys.argv) > 2 and sys.argv[1] == "police":
        s, u = load(SEEN, {}), used(); slug = lambda x: norm(x).split("/")[-1]; have = {slug(x) for x in u if "police.uk" in x}
        new = [x for x in sys.argv[2:] if "police:" + slug(x) not in s and slug(x) not in have]
        print("\n".join(f"police:{slug(x)} | {x}" for x in new) or "NO NEW POLICE ITEMS")
    elif len(sys.argv) > 2 and sys.argv[1] == "list":
        q = queue(sys.argv[2])
        if not q: print("QUEUE EMPTY")
        arch = [(k, words(k.replace("-", " ") + " " + v.get("h", "") + " " + v.get("s", ""))) for k, v in load(os.path.join(ROOT, "data", "archive.json"), {}).items() if isinstance(v, dict)]
        for k, at, i in q:
            print(f"{k} | {i['id']} | first seen {at:%d %b %H:%M} | published {i.get('time') or 'no date given: check the page'} | {i['source']}\n   {i['title']}\n   {i['url']}")
            m = maybe_covered(i, arch)
            if m: print("   MAYBE COVERED, read first: " + ", ".join(m))
            x = i.get("text") or i.get("summary") or ""
            if x: print("   " + " ".join(x.split())[:260])
    else: sys.exit(__doc__)
