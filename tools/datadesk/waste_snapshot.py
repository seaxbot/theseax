"""One-off snapshot for The Seax's weekend recycling analysis (25 Dec 2026). Downloads Defra's local authority
collected waste statistics (annual results 2024/25, LA and regional spreadsheet, release tables) and the fly-tipping
statistics (2024/25, local authority file), keeps every raw file and the release pages, and converts each sheet to CSV.
Open Government Licence data from GOV.UK.
Usage: python3 waste_snapshot.py OUTDIR"""
import json, os, re, sys, time, hashlib, urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
RAW = os.path.join(OUT, "raw"); CSV = os.path.join(OUT, "csv"); PAGES = os.path.join(OUT, "pages")
for d in (RAW, CSV, PAGES):
    os.makedirs(d, exist_ok=True)
H = {"User-Agent": "TheSeax-datadesk/1.0 (theseax.com)"}

def get(url, binary=False):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=180) as r:
                b = r.read()
                return b if binary else b.decode("utf-8", "replace")
        except Exception as e:
            print("retry", i, url, e); time.sleep(5 * (i + 1))
    print("FAILED", url); return None

PAGES_WANTED = {
    "lacw": "/government/statistics/local-authority-collected-waste-management-annual-results",
    "fly": "/government/statistics/fly-tipping-statistics-for-england",
}
EXTRA_HTML = {
    "lacw_release": "/government/statistics/local-authority-collected-waste-management-annual-results/local-authority-collected-waste-management-annual-results-202425",
    "lacw_method": "/government/statistics/local-authority-collected-waste-management-annual-results/local-authority-collected-waste-management-in-england-methodological-summary-202425",
    "fly_release": "/government/statistics/fly-tipping-statistics-for-england/fly-tipping-statistics-for-england-2024-to-2025",
}
manifest = {"_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "files": []}
for key, path in EXTRA_HTML.items():
    h = get("https://www.gov.uk" + path)
    if h:
        open(os.path.join(PAGES, key + ".html"), "w").write(h)
        manifest["files"].append({"key": key, "url": "https://www.gov.uk" + path, "file": "pages/" + key + ".html"})
for key, path in PAGES_WANTED.items():
    txt = get("https://www.gov.uk/api/content" + path)
    if not txt:
        continue
    open(os.path.join(PAGES, key + ".json"), "w").write(txt)
    d = json.loads(txt)
    det = d.get("details", {})
    print(key, "first", d.get("first_published_at"), "public_updated", d.get("public_updated_at"))
    for a in det.get("attachments") or []:
        url = a.get("url") or ""
        title = a.get("title") or ""
        if url.startswith("/"):
            url = "https://www.gov.uk" + url
        print(" att:", title, url)
        if not re.search(r"\.(xlsx|xls|ods|csv)$", url, re.I):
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
    if f.lower().endswith(".csv"):
        continue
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
