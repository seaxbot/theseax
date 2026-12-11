#!/usr/bin/env python3
"""One-off (owner, 11 Dec 2026): find openly licensed photos of the Circus Tavern, Purfleet, through the years,
and of the darts players in the feature, on Wikimedia Commons. Saves metadata and 1200px copies to OUT."""
import json, os, sys, time, urllib.parse, urllib.request
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
UA = "TheSeaxPhotoDesk/1.0 (+https://theseax.com/about/; info@theseax.com)"
API = "https://commons.wikimedia.org/w/api.php"
def get(params):
    u = API + "?" + urllib.parse.urlencode(dict(params, format="json"))
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            print("retry", e); time.sleep(5 * (i + 1))
    return {}
titles = []
for q in ["Circus Tavern Purfleet", "\"Circus Tavern\"", "Circus Tavern darts", "Purfleet Arterial Road Meads Corner",
          "PDC World Darts Championship Circus Tavern"]:
    d = get({"action": "query", "list": "search", "srsearch": q, "srnamespace": 6, "srlimit": 50})
    titles += [x["title"] for x in d.get("query", {}).get("search", [])]
    time.sleep(1)
for cat in ["Category:Circus Tavern", "Category:Circus Tavern, Purfleet", "Category:Purfleet"]:
    d = get({"action": "query", "list": "categorymembers", "cmtitle": cat, "cmtype": "file", "cmlimit": 200})
    titles += [x["title"] for x in d.get("query", {}).get("categorymembers", [])]
    time.sleep(1)
people = {}
for p in ["Phil Taylor darts", "Raymond van Barneveld", "Dennis Priestley", "John Part darts", "Barry Hearn", "Sid Waddell", "Kevin Painter darts"]:
    d = get({"action": "query", "list": "search", "srsearch": p, "srnamespace": 6, "srlimit": 10})
    people[p] = [x["title"] for x in d.get("query", {}).get("search", [])]
    titles += people[p]
    time.sleep(1)
titles = list(dict.fromkeys(titles))
meta = []
for i in range(0, len(titles), 40):
    d = get({"action": "query", "titles": "|".join(titles[i:i+40]), "prop": "imageinfo",
             "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 1200})
    for pg in d.get("query", {}).get("pages", {}).values():
        ii = (pg.get("imageinfo") or [{}])[0]
        em = ii.get("extmetadata", {})
        v = lambda k: (em.get(k) or {}).get("value", "")
        meta.append({"title": pg.get("title"), "thumb": ii.get("thumburl"), "page": ii.get("descriptionurl"),
                     "w": ii.get("width"), "h": ii.get("height"), "mime": ii.get("mime"),
                     "license": v("LicenseShortName"), "artist": v("Artist"), "date": v("DateTimeOriginal") or v("DateTime"),
                     "desc": v("ImageDescription")[:400], "credit": v("Credit")[:300]})
    time.sleep(1)
json.dump({"people": people, "files": meta}, open(os.path.join(OUT, "meta.json"), "w"), indent=1, ensure_ascii=False)
for m in meta:
    t = (m["title"] or "").lower()
    if m.get("thumb") and ("circus" in t or "purfleet" in t or any(m["title"] in v for v in people.values())) and (m.get("mime") or "").startswith("image/"):
        fn = "".join(c if c.isalnum() or c in "-_." else "_" for c in m["title"][5:])[:120]
        if not fn.lower().endswith((".jpg", ".jpeg", ".png")): fn += ".jpg"
        try:
            with urllib.request.urlopen(urllib.request.Request(m["thumb"], headers={"User-Agent": UA}), timeout=60) as r:
                open(os.path.join(OUT, fn), "wb").write(r.read())
        except Exception as e:
            print("img fail", m["title"], e)
        time.sleep(1)
print("files", len(meta))
