"""One-off snapshot for The Seax's weekend street names analysis (18 Dec 2026).
Downloads, in full, and keeps what is needed to recount every figure:
  1. OS Open Names (CSV, Great Britain): every named road in Great Britain, plus every Essex row untouched.
  2. OS Open Roads (GeoPackage, Great Britain): every named road link in and around Essex (second source).
  3. OS Boundary-Line (GeoPackage): the 14 council area outlines, used to place Open Roads links.
  4. HM Land Registry Price Paid Data (complete file, streamed): every street named in an Essex sale (third source).
All Open Government Licence. Usage: python3 streetnames_snapshot.py OUTDIR"""
import csv, gzip, hashlib, io, json, os, sys, time, urllib.request, zipfile, glob, collections, traceback

OUT = sys.argv[1]; WORK = "/tmp/sn-work"
os.makedirs(OUT, exist_ok=True); os.makedirs(WORK, exist_ok=True)
H = {"User-Agent": "TheSeax-datadesk/1.0 (theseax.com)"}
MAN = {"_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "files": [], "notes": {}}
ESSEX = ["Basildon", "Braintree", "Brentwood", "Castle Point", "Chelmsford", "Colchester", "Epping Forest", "Harlow",
         "Maldon", "Rochford", "Southend-on-Sea", "Tendring", "Thurrock", "Uttlesford"]

def opener(url, timeout=300):
    return urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=timeout)

def save_man():
    json.dump(MAN, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)

def download(url, path):
    for i in range(4):
        try:
            h = hashlib.sha256(); n = 0
            with opener(url) as r, open(path, "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    f.write(b); h.update(b); n += len(b)
                MAN["files"].append({"url": url, "bytes": n, "sha256": h.hexdigest(), "lastModified": r.headers.get("Last-Modified")})
            print("got", url, n); save_man(); return path
        except Exception as e:
            print("retry", i, url, e); time.sleep(8 * (i + 1))
    raise SystemExit("FAILED " + url)

def product(pid, fmt, sub=None):
    meta = json.loads(opener("https://api.os.uk/downloads/v1/products/" + pid).read())
    MAN["notes"][pid] = {"version": meta.get("version"), "name": meta.get("name")}
    lst = json.loads(opener("https://api.os.uk/downloads/v1/products/%s/downloads" % pid).read())
    print(pid, meta.get("version"), [(d["area"], d["format"], d.get("subformat"), d["size"]) for d in lst if d["area"] == "GB"])
    for d in lst:
        if d["area"] == "GB" and d["format"].lower() == fmt.lower():
            return download(d["url"], os.path.join(WORK, pid + ".zip"))
    raise SystemExit("no " + fmt + " for " + pid)

def opennames():
    z = zipfile.ZipFile(product("OpenNames", "CSV"))
    names = z.namelist()
    for n in names:
        if "header" in n.lower() or n.lower().endswith((".txt",)):
            print("doc", n)
    hdr = None
    for n in names:
        if "header" in n.lower() and n.lower().endswith(".csv"):
            hdr = next(csv.reader(io.TextIOWrapper(z.open(n), "utf-8-sig")))
    print("header", hdr)
    hdr = [h.strip() for h in hdr]; ix = {h: i for i, h in enumerate(hdr)}
    def g(r, k): return r[ix[k]]
    ess = csv.writer(gzip.open(os.path.join(OUT, "opennames_essex_rows.csv.gz"), "wt", encoding="utf-8", newline="")); ess.writerow(hdr)
    gbcols = ["ID", "NAME1", "NAME2", "LOCAL_TYPE", "GEOMETRY_X", "GEOMETRY_Y", "POPULATED_PLACE", "DISTRICT_BOROUGH", "COUNTY_UNITARY", "COUNTRY"]
    fgb = gzip.open(os.path.join(OUT, "opennames_gb_roads.csv.gz"), "wt", encoding="utf-8", newline=""); gb = csv.writer(fgb); gb.writerow(gbcols)
    types = collections.Counter(); ne = 0
    for n in names:
        if not n.lower().endswith(".csv") or "header" in n.lower(): continue
        for r in csv.reader(io.TextIOWrapper(z.open(n), "utf-8-sig")):
            if len(r) != len(hdr): print("bad row", n, len(r)); continue
            types[(g(r, "TYPE"), g(r, "LOCAL_TYPE"))] += 1
            if "Named Road" in g(r, "LOCAL_TYPE"): gb.writerow([g(r, c) for c in gbcols])
            cu, db = g(r, "COUNTY_UNITARY"), g(r, "DISTRICT_BOROUGH")
            if cu in ("Essex", "Southend-on-Sea", "Thurrock") or db in ("Southend-on-Sea", "Thurrock"): ess.writerow(r); ne += 1
    fgb.close(); MAN["notes"]["types"] = {"|".join(k): v for k, v in types.most_common()}; MAN["notes"]["essexRows"] = ne
    del ess; save_man(); os.remove(os.path.join(WORK, "OpenNames.zip"))

def openroads():
    import geopandas as gpd
    z = zipfile.ZipFile(product("BoundaryLine", "GeoPackage")); z.extractall(WORK + "/bl"); z.close()
    gp = glob.glob(WORK + "/bl/**/*.gpkg", recursive=True)[0]
    import pyogrio
    print(pyogrio.list_layers(gp))
    b = gpd.read_file(gp, layer="district_borough_unitary"); print(list(b.columns))
    nm = [c for c in b.columns if c.lower() == "name"][0]
    def short(n):
        for e in ESSEX:
            if n.startswith(e): return e
    b["area"] = b[nm].map(short); b = b[b["area"].notna()][["area", nm, "geometry"]].copy()
    print(b[["area", nm]]); b.to_file(os.path.join(OUT, "essex_boundaries_27700.geojson"), driver="GeoJSON")
    bounds = tuple(b.total_bounds); print(bounds)
    import shutil; shutil.rmtree(WORK + "/bl"); os.remove(os.path.join(WORK, "BoundaryLine.zip"))
    z = zipfile.ZipFile(product("OpenRoads", "GeoPackage")); z.extractall(WORK + "/or"); z.close(); os.remove(os.path.join(WORK, "OpenRoads.zip"))
    gp = glob.glob(WORK + "/or/**/*.gpkg", recursive=True)[0]; print(pyogrio.list_layers(gp))
    r = gpd.read_file(gp, layer="road_link", bbox=bounds); print(len(r), list(r.columns))
    low = {c.lower(): c for c in r.columns}
    nc = low.get("name_1") or low.get("name1"); r = r[r[nc].notna()].copy()
    mid = r.copy(); mid["geometry"] = r.geometry.interpolate(0.5, normalized=True)
    j = gpd.sjoin(mid, b[["area", "geometry"]], predicate="within", how="inner")
    j["mx"] = j.geometry.x.round(1); j["my"] = j.geometry.y.round(1); j["glen"] = r.geometry.length.round(1)
    keep = [c for c in j.columns if c not in ("geometry", "index_right")]
    j[keep].to_csv(os.path.join(OUT, "openroads_essex_named_links.csv.gz"), index=False, compression="gzip"); print(len(j)); save_man()

def ppd():
    url = "https://price-paid-data.publicdata.landregistry.gov.uk/pp-complete.csv"
    agg = {}; n = 0; last = ""
    with opener(url, 600) as r:
        MAN["files"].append({"url": url, "bytes": r.headers.get("Content-Length"), "lastModified": r.headers.get("Last-Modified")})
        for row in csv.reader(io.TextIOWrapper(r, "utf-8", errors="replace", newline="")):
            n += 1
            if len(row) < 14: continue
            if row[13] not in ("ESSEX", "SOUTHEND-ON-SEA", "THURROCK"): continue
            k = (row[9], row[10], row[11], row[12], row[13]); d = row[2][:10]; a = agg.setdefault(k, [0, d, d])
            a[0] += 1; a[1] = min(a[1], d); a[2] = max(a[2], d); last = max(last, d)
    with gzip.open(os.path.join(OUT, "ppd_essex_streets.csv.gz"), "wt", newline="") as f:
        w = csv.writer(f); w.writerow(["street", "locality", "town", "district", "county", "sales", "first", "last"])
        for k, v in sorted(agg.items()): w.writerow(list(k) + v)
    MAN["notes"]["ppd"] = {"rows": n, "essexStreets": len(agg), "latestSale": last}; save_man(); print(MAN["notes"]["ppd"])

for fn in (opennames, openroads, ppd):
    try: fn()
    except BaseException: traceback.print_exc(); MAN["notes"]["error_" + fn.__name__] = traceback.format_exc()[-600:]; save_man()
for f in sorted(os.listdir(OUT)): print(f, os.path.getsize(os.path.join(OUT, f)))
