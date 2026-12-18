"""Second, independent count for The Seax's weekend street names analysis (18 Dec 2026). From OS Open Roads (whole of
Great Britain) and HM Land Registry Price Paid Data (England and Wales): every road whose name ends in "Chase", and how
many separate roads share each name. Open Government Licence. Usage: python3 streetnames_gbcheck.py OUTDIR"""
import csv, gzip, io, json, os, re, sys, glob, collections, traceback, zipfile
sys.argv = [sys.argv[0], sys.argv[1]]
import importlib.util
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "streetnames_snapshot.py")).read().split("for fn in (opennames")[0]
exec(src)

def norm(s): return re.sub(r"\s+", " ", re.sub(r"['’.`]", "", s)).strip().lower()

def roads():
    import pyogrio, geopandas as gpd
    z = zipfile.ZipFile(product("OpenRoads", "GeoPackage")); z.extractall(WORK + "/or"); z.close(); os.remove(os.path.join(WORK, "OpenRoads.zip"))
    gp = glob.glob(WORK + "/or/**/*.gpkg", recursive=True)[0]
    d = pyogrio.read_dataframe(gp, layer="road_link", columns=["name_1", "road_name_toid"], read_geometry=False, where="name_1 IS NOT NULL")
    d["k"] = d.name_1.map(norm); print(len(d), d.road_name_toid.isna().sum())
    c = d.groupby("k").road_name_toid.nunique()
    c.rename("roads").to_csv(os.path.join(OUT, "openroads_gb_name_counts.csv.gz"), compression="gzip")
    g = gpd.read_file(gp, layer="road_link", where="name_1 LIKE '%Chase'")
    g["mx"] = g.geometry.centroid.x.round(1); g["my"] = g.geometry.centroid.y.round(1)
    g[["name_1", "road_name_toid", "start_node", "end_node", "mx", "my", "length"]].to_csv(os.path.join(OUT, "openroads_gb_chase_links.csv"), index=False)
    print("chase links", len(g), "roads", g.road_name_toid.nunique()); save_man()

def ppdgb():
    url = "https://price-paid-data.publicdata.landregistry.gov.uk/pp-complete.csv"
    seen = collections.defaultdict(set); ch = collections.Counter()
    with opener(url, 600) as r:
        for row in csv.reader(io.TextIOWrapper(r, "utf-8", errors="replace", newline="")):
            if len(row) < 14 or not row[9]: continue
            k = norm(row[9]); seen[k].add((row[11], row[12]))
            if k.endswith(" chase"): ch[(row[9], row[10], row[11], row[12], row[13])] += 1
    with gzip.open(os.path.join(OUT, "ppd_ew_name_counts.csv.gz"), "wt", newline="") as f:
        w = csv.writer(f); w.writerow(["k", "town_district_pairs"]); [w.writerow([k, len(v)]) for k, v in sorted(seen.items())]
    with open(os.path.join(OUT, "ppd_ew_chase.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["street", "locality", "town", "district", "county", "sales"]); [w.writerow(list(k) + [v]) for k, v in sorted(ch.items())]
    print("ppd chase", len(ch)); save_man()

for fn in (roads, ppdgb):
    try: fn()
    except BaseException: traceback.print_exc()
for f in sorted(os.listdir(OUT)): print(f, os.path.getsize(os.path.join(OUT, f)))
