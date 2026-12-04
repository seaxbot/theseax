"""One-off snapshot of the Department for Transport road casualty open data (STATS19) for Essex, for The Seax's
weekend analysis (weekend feature desk, 4 Dec 2026). Downloads the national collision, casualty and vehicle files for
the last five years, keeps every row for the 14 Essex council areas, and saves the DfT data guide, the DfT local
authority tables and ONS population figures for an independent check. Open Government Licence data.
Writes OUT/*.csv, OUT/*.json, OUT/manifest.json."""
import csv, io, json, os, re, sys, time, urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "TheSeax-datadesk/1.0 (theseax.com)"}
BASE = "https://data.dft.gov.uk/road-accidents-safety-data/"
ESSEX = {"E07000066": "Basildon", "E07000067": "Braintree", "E07000068": "Brentwood", "E07000069": "Castle Point",
         "E07000070": "Chelmsford", "E07000071": "Colchester", "E07000072": "Epping Forest", "E07000073": "Harlow",
         "E07000074": "Maldon", "E07000075": "Rochford", "E07000076": "Tendring", "E07000077": "Uttlesford",
         "E06000033": "Southend-on-Sea", "E06000034": "Thurrock"}
man = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "files": {}, "errors": []}


def fetch(url, dest=None, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=300) as r:
                if dest:
                    with open(dest, "wb") as f:
                        while True:
                            b = r.read(1 << 20)
                            if not b:
                                break
                            f.write(b)
                    return dest
                return r.read()
        except Exception as e:
            print("retry", i, url, e)
            if "404" in str(e):
                break
            time.sleep(5 * (i + 1))
    man["errors"].append(url)
    return None


# 1. Resource list from data.gov.uk (so we know the exact current file names)
urls = []
for q in ("package_show?id=road-accidents-safety-data", "package_search?q=road+safety+data+stats19&rows=5"):
    ck = fetch("https://ckan.publishing.service.gov.uk/api/action/" + q)
    if not ck:
        continue
    open(os.path.join(OUT, "ckan-%s.json" % q.split("?")[0]), "wb").write(ck)
    urls += re.findall(r'"url":\s*"(https?://[^"]+)"', ck.decode("utf-8", "replace"))
idx_page = fetch(BASE)
if idx_page:
    open(os.path.join(OUT, "dft-bucket-index.txt"), "wb").write(idx_page[:400000])
    urls += [BASE + k for k in re.findall(r"<Key>([^<]+)</Key>", idx_page.decode("utf-8", "replace"))]
print(len(urls), "resources listed")
for u in urls:
    print("  ", u)


def pick(pattern, fallbacks):
    for u in urls:
        if re.search(pattern, u, re.I):
            return u
    return fallbacks


# 2. Five-year national files, filtered to Essex council areas (plus anything Essex Police recorded, flagged)
def filter_file(url, name, keep_idx=None):
    tmp = "/tmp/" + name + ".csv"
    if not fetch(url, tmp):
        return None
    kept, n, idx = [], 0, set()
    with open(tmp, newline="", encoding="utf-8-sig", errors="replace") as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames
        dcol = next((c for c in cols if "ons_district" in c), None)
        icol = next((c for c in cols if c in ("collision_index", "accident_index")), None)
        for row in rd:
            n += 1
            if keep_idx is not None:
                if row.get(icol) in keep_idx:
                    kept.append(row)
            elif row.get(dcol) in ESSEX or row.get("police_force") == "42":
                kept.append(row)
                idx.add(row.get(icol))
    with open(os.path.join(OUT, name + ".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(kept)
    man["files"][name] = {"url": url, "rows_national": n, "rows_kept": len(kept), "columns": cols}
    print(name, n, "national rows,", len(kept), "kept")
    os.remove(tmp)
    return idx


col5 = pick(r"collision-last-5-years\.csv$", BASE + "dft-road-casualty-statistics-collision-last-5-years.csv")
cas5 = pick(r"casualty-last-5-years\.csv$", BASE + "dft-road-casualty-statistics-casualty-last-5-years.csv")
veh5 = pick(r"vehicle-last-5-years\.csv$", BASE + "dft-road-casualty-statistics-vehicle-last-5-years.csv")
idx = None if os.environ.get("SKIP_BIG") else filter_file(col5, "collision-5yr")
if idx:
    filter_file(cas5, "casualty-5yr", idx)
    filter_file(veh5, "vehicle-5yr", idx)

# 3. The newest single-year files, as a second source for the latest year
for yr in (() if os.environ.get("SKIP_BIG") else ("2025", "2024")):
    c1 = pick(r"collision-%s\.csv$" % yr, BASE + "dft-road-casualty-statistics-collision-%s.csv" % yr)
    i1 = filter_file(c1, "collision-%s" % yr)
    if i1:
        c2 = pick(r"casualty-%s\.csv$" % yr, BASE + "dft-road-casualty-statistics-casualty-%s.csv" % yr)
        filter_file(c2, "casualty-%s" % yr, i1)
        break

# 4. Data guide (code meanings)
for u in [x for x in urls if re.search(r"guide.*\.(xlsx|csv)$", x, re.I) and "dft" in x.lower()][-3:] + [
        BASE + "dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx",
        BASE + "dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2024.xlsx"]:
    d = fetch(u, os.path.join(OUT, "data-guide.xlsx"))
    if d:
        man["files"]["data-guide"] = {"url": u}
        break

# 5. DfT published tables by local authority (RAS40), via the GOV.UK content API
for path in ["/government/statistical-data-sets/road-safety-statistics-data-tables",
             "/government/collections/road-safety-statistics",
             "/government/statistics/reported-road-casualties-great-britain-annual-report-2025"]:
    j = fetch("https://www.gov.uk/api/content" + path)
    if not j:
        continue
    nm = "govuk-" + path.rstrip("/").split("/")[-1][:40] + ".json"
    open(os.path.join(OUT, nm), "wb").write(j)
    for u in sorted(set(re.findall(r'https://assets\.publishing\.service\.gov\.uk/[^"\s]+?\.(?:ods|xlsx|csv)', j.decode("utf-8", "replace")))):
        low = u.lower()
        if "ras4001" in low or "ras4002" in low or "ras0403" in low or "ras4" in low.split("/")[-1][:5] or "ras04" in low.split("/")[-1][:5]:
            fn = "dft-" + u.split("/")[-1]
            if fetch(u, os.path.join(OUT, fn)):
                man["files"][fn] = {"url": u}

# 6. Population, ONS mid-year estimates via Nomis (all ages, latest year)
geo = ",".join(ESSEX)
for ds in ("NM_2002_1", "NM_31_1"):
    u = ("https://www.nomisweb.co.uk/api/v01/dataset/%s.data.csv?geography=%s&date=latest&gender=0&c_age=200"
         "&measures=20100&select=date_name,geography_name,geography_code,obs_value" % (ds, geo))
    if ds == "NM_31_1":
        u = ("https://www.nomisweb.co.uk/api/v01/dataset/NM_31_1.data.csv?geography=%s&date=latest&sex=7&age=0"
             "&measures=20100&select=date_name,geography_name,geography_code,obs_value" % geo)
    d = fetch(u, os.path.join(OUT, "population-%s.csv" % ds))
    if d:
        man["files"]["population-" + ds] = {"url": u}

json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "columns"} for k, v in man["files"].items()}, indent=1))
print("errors", man["errors"])
