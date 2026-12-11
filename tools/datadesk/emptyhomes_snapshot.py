"""One-off snapshot for The Seax's weekend empty homes analysis (11 Dec 2026). Downloads the official MHCLG Council
Taxbase files (2026, 2025, 2024, 2023), Live Table 615 (vacant dwellings by district) and the release pages, keeps
every raw file, and converts each spreadsheet sheet to CSV. Open Government Licence data from GOV.UK.
Usage: python3 emptyhomes_snapshot.py OUTDIR"""
import json, os, re, sys, time, hashlib, urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
RAW = os.path.join(OUT, "raw"); CSV = os.path.join(OUT, "csv"); PAGES = os.path.join(OUT, "pages")
for d in (RAW, CSV, PAGES):
    os.makedirs(d, exist_ok=True)
H = {"User-Agent": "TheSeax-datadesk/1.0 (theseax.com)"}

def get(url, binary=False):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=120) as r:
                b = r.read()
                return b if binary else b.decode("utf-8", "replace")
        except Exception as e:
            print("retry", i, url, e); time.sleep(5 * (i + 1))
    print("FAILED", url); return None

PAGES_WANTED = {
    "ctb2026": "/government/statistics/council-taxbase-2026-in-england",
    "ctb2025": "/government/statistics/council-taxbase-2025-in-england",
    "ctb2024": "/government/statistics/council-taxbase-2024-in-england",
    "ctb2023": "/government/statistics/council-taxbase-2023-in-england",
    "lt615": "/government/statistical-data-sets/live-tables-on-dwelling-stock-including-vacants",
}
manifest = {"_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "files": []}
for key, path in PAGES_WANTED.items():
    txt = get("https://www.gov.uk/api/content" + path)
    if not txt:
        continue
    open(os.path.join(PAGES, key + ".json"), "w").write(txt)
    d = json.loads(txt)
    det = d.get("details", {})
    atts = det.get("attachments") or []
    for a in atts:
        url = a.get("url") or ""
        title = a.get("title") or ""
        if key == "lt615" and "615" not in title and "615" not in url:
            continue
        if url.startswith("/"):
            url = "https://www.gov.uk" + url
        if not re.search(r"\.(xlsx|xls|ods|csv)$", url, re.I):
            # html attachments: save the rendered page too
            if a.get("attachment_type") == "html" or "/government/" in url:
                h = get(url)
                if h:
                    fn = key + "_" + re.sub(r"[^a-z0-9]+", "-", title.lower())[:60] + ".html"
                    open(os.path.join(PAGES, fn), "w").write(h)
                    manifest["files"].append({"key": key, "title": title, "url": url, "file": "pages/" + fn})
            continue
        b = get(url, binary=True)
        if not b:
            continue
        fn = key + "_" + url.rsplit("/", 1)[-1]
        open(os.path.join(RAW, fn), "wb").write(b)
        manifest["files"].append({"key": key, "title": title, "url": url, "file": "raw/" + fn,
                                  "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)})
        print("saved", fn, len(b))

import pandas as pd
for f in sorted(os.listdir(RAW)):
    p = os.path.join(RAW, f)
    eng = "odf" if f.lower().endswith(".ods") else None
    try:
        x = pd.ExcelFile(p, engine=eng)
    except Exception as e:
        print("cannot open", f, e); continue
    print(f, x.sheet_names)
    for s in x.sheet_names:
        try:
            x.parse(s, header=None).to_csv(os.path.join(CSV, f.rsplit(".", 1)[0] + "__" + re.sub(r"[^A-Za-z0-9]+", "_", s) + ".csv"),
                                           index=False, header=False)
        except Exception as e:
            print("sheet fail", f, s, e)
json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
print(json.dumps(manifest, indent=1))
