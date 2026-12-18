#!/usr/bin/env python3
"""Recount for The Seax's weekend street names analysis (18 Dec 2026). Computes every figure in the story, the charts and
the look-up straight from the raw snapshot files on the branches "streetnames-snapshot" (OS Open Names October 2026, OS
Open Roads, Land Registry) and "streetnames-gbcheck" (OS Open Roads and Land Registry for Great Britain).
Usage: python3 tools/datadesk/streetnames_recount_2026_12.py SNAPDIR GBCHECKDIR   (from the repo root)

METHOD. A street is an OS Open Names entry of the type "Named Road". Entries with the same name within 500 metres of each
other are counted once. Names are compared without apostrophes, full stops or capitals (St Mary's Road = St Marys Road).
Council area is the one OS gives for the road. Essex = the 12 districts plus Southend-on-Sea and Thurrock."""
import collections, csv, gzip, json, os, re, sys
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
SNAP, GBC = sys.argv[1], sys.argv[2]
D = 500
WY = ["Leeds", "Bradford", "Calderdale", "Kirklees", "Wakefield"]
MET = {"West Yorkshire": WY, "South Yorkshire": ["Barnsley", "Doncaster", "Rotherham", "Sheffield"],
       "Greater Manchester": ["Bolton", "Bury", "Manchester", "Oldham", "Rochdale", "Salford", "Stockport", "Tameside", "Trafford", "Wigan"],
       "West Midlands": ["Birmingham", "Coventry", "Dudley", "Sandwell", "Solihull", "Walsall", "Wolverhampton"],
       "Tyne and Wear": ["Gateshead", "Newcastle upon Tyne", "North Tyneside", "South Tyneside", "Sunderland"],
       "Merseyside": ["Knowsley", "Liverpool", "Sefton", "St. Helens", "St Helens", "Wirral"]}
MET = {d: m for m, ds in MET.items() for d in ds}
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"['’.`]", "", s)).strip().lower()
g = pd.read_csv(os.path.join(SNAP, "opennames_gb_roads.csv.gz"), dtype=str, keep_default_na=False)
g = g[g.LOCAL_TYPE == "Named Road"].reset_index(drop=True)
g["k"] = g.NAME1.map(norm); raw = len(g)
X = g[["GEOMETRY_X", "GEOMETRY_Y"]].astype(float).values
par = list(range(len(g)))
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for k, ix in g.groupby("k").indices.items():
    if len(ix) > 1:
        for i, j in cKDTree(X[ix]).query_pairs(D):
            a, b = find(ix[i]), find(ix[j])
            if a != b: par[max(a, b)] = min(a, b)
g["c"] = [find(i) for i in range(len(g))]
g = g.drop_duplicates("c").copy()
g["county"] = [("Essex" if c in ("Essex", "Southend-on-Sea", "Thurrock") else c) if c else MET.get(d, d or "?") for c, d in zip(g.COUNTY_UNITARY, g.DISTRICT_BOROUGH)]
g["last"] = g.k.str.split().str[-1]
e = g[g.county == "Essex"].copy()
e["area"] = [d or c for d, c in zip(e.DISTRICT_BOROUGH, e.COUNTY_UNITARY)]
assert e.area.nunique() == 14
gbn = g.k.value_counts(); en = e.k.value_counts()
# the spelling shown for each name: the commonest spelling on the list
disp = e.groupby("k").NAME1.agg(lambda s: s.value_counts().index[0]).to_dict()
F = {"gbStreets": len(g), "essexStreets": len(e), "essexNames": int(en.size), "rawGB": raw}
ch = g[g["last"] == "chase"]; ech = e[e["last"] == "chase"]
F["chaseGB"] = len(ch); F["chaseEssex"] = len(ech); F["chaseShare"] = round(len(ech) / len(ch) * 100, 1)
F["chaseByCounty"] = ch.county.value_counts().head(8).to_dict()
F["theChaseEssex"] = int(en["the chase"]); F["theChaseGB"] = int(gbn["the chase"])
F["essexShareOfAll"] = round(len(e) / len(g) * 100, 1)
F["top"] = [{"name": disp[k], "essex": int(v), "gb": int(gbn[k]), "gbRank": int((gbn > gbn[k]).sum() + 1)} for k, v in en.head(15).items()]
F["gbTop"] = [(k, int(v)) for k, v in gbn.head(8).items()]
one = [k for k in en.index if gbn[k] == 1]
F["uniqueNames"] = len(one); F["uniquePct"] = round(len(one) / en.size * 100, 1)
F["theStreetEssex"] = int(en["the street"])
g["la"] = [d or c for d, c in zip(g.DISTRICT_BOROUGH, g.COUNTY_UNITARY)]
la = g.groupby(["la", "COUNTY_UNITARY"]).agg(n=("k", "size"), c=("last", lambda s: int((s == "chase").sum()))).reset_index()
la["r"] = la.c / la.n * 1000
F["councilAreasGB"] = len(la); F["topRates"] = [[r.la, round(r.r, 1), int(r.c)] for r in la.sort_values("r", ascending=False).head(8).itertuples()]
F["topCounts"] = [[r.la, int(r.c)] for r in la.sort_values("c", ascending=False).head(4).itertuples()]
A = {}
for a, d in e.groupby("area"):
    vc = d.k.value_counts(); n = int((d["last"] == "chase").sum())
    A[a] = {"streets": len(d), "names": int(vc.size), "chase": n, "per1000": round(n / len(d) * 1000, 1), "oneIn": round(len(d) / n),
            "top": [[disp[k], int(v)] for k, v in sorted(vc.items(), key=lambda t: (-t[1], t[0]))[:5]], "unique": sum(1 for k in vc.index if gbn[k] == 1)}
for i, a in enumerate(sorted(A, key=lambda a: -A[a]["per1000"])): A[a]["rank"] = i + 1
F["chasePer1000Essex"] = round(len(ech) / len(e) * 1000, 1); F["chasePer1000RestGB"] = round((len(ch) - len(ech)) / (len(g) - len(e)) * 1000, 1)
F["festive"] = {p: int(e.k.str.contains(p).sum()) for p in (r"^holly(?:tree)?\b", r"^ivy\b", r"\brobins?\b(?! hood)", r"\bpartridge\b", r"\bpear ?trees?\b", r"^star lane$")}
# ---- second source: OS Open Roads, whole of Great Britain, road name identifiers, placed by the OS Boundary-Line outlines
from matplotlib.path import Path
gj = json.load(open(os.path.join(SNAP, "essex_boundaries_27700.geojson")))
P = [(f["properties"]["area"], Path(poly[0])) for f in gj["features"] for poly in f["geometry"]["coordinates"]]
l = pd.read_csv(os.path.join(GBC, "openroads_gb_chase_links.csv"), dtype=str)
l = l[l.name_1.map(norm).str.split().str[-1] == "chase"]   # leaves out Chipchase, Steeplechase
r = l.groupby("road_name_toid").agg(x=("mx", lambda s: s.astype(float).mean()), y=("my", lambda s: s.astype(float).mean()))
r["a"] = [next((a for a, p in P if p.contains_point((x, y))), None) for x, y in zip(r.x, r.y)]
F["check_openroads"] = {"chaseGB": len(r), "chaseEssex": int(r.a.notna().sum()), "share": round(r.a.notna().mean() * 100, 1), "byArea": r.a.value_counts().to_dict()}
orc = pd.read_csv(os.path.join(GBC, "openroads_gb_name_counts.csv.gz"), keep_default_na=False).set_index("k").roads
cc = orc.reindex(one)
F["check_unique"] = {"alsoOneInOpenRoads": int((cc == 1).sum()), "notInOpenRoads": int(cc.isna().sum()), "moreThanOne": int((cc > 1).sum())}
F["check_gbtop"] = orc.sort_values(ascending=False).head(6).to_dict()
el = pd.read_csv(os.path.join(SNAP, "openroads_essex_named_links.csv.gz"), dtype=str, keep_default_na=False)
el["k"] = el.name_1.map(norm); t = el.drop_duplicates(["k", "road_name_toid"]).k.value_counts()
F["check_top"] = {disp[k]: int(t.get(k, 0)) for k in en.head(15).index}
p = pd.read_csv(os.path.join(GBC, "ppd_ew_chase.csv"), keep_default_na=False).drop_duplicates(["street", "town", "district"])
F["check_landregistry"] = {"englandWales": len(p), "essex": int(p.county.isin(["ESSEX", "SOUTHEND-ON-SEA", "THURROCK"]).sum()), "byCounty": p.county.value_counts().head(5).to_dict()}
F["openNamesAlsoInOpenRoads"] = round(len([k for k in en.index if k in orc.index]) / en.size * 100, 1)
lst = sorted(ech.NAME1.unique()); F["chaseNames"] = len(lst)
if __name__ == "__main__":
    print(json.dumps(F, indent=1, ensure_ascii=False))
    for a in sorted(A, key=lambda a: -A[a]["per1000"]): print(a, A[a])
    S = {"Southend-on-Sea": "Southend"}
    os.makedirs("data/streetnames", exist_ok=True)
    keep = {k: v for k, v in F.items() if not k.startswith("check_")}
    areas = sorted(S.get(a, a) for a in A)
    json.dump({"source": "The Seax analysis of OS Open Names, October 2026. Contains OS data © Crown copyright and database right 2026, Open Government Licence",
               "facts": keep, "checks": {k: v for k, v in F.items() if k.startswith("check_")}, "areas": {S.get(a, a): A[a] for a in sorted(A)}},
              open("data/streetnames/essex-2026-12.json", "w"), ensure_ascii=False, indent=1)
    # look-up: names -> [shown name, streets in Great Britain, [[area index, place index or -1], ...]]
    places = sorted(x for x in e.POPULATED_PLACE.unique() if x); pi = {x: i for i, x in enumerate(places)}; ai = {a: i for i, a in enumerate(areas)}
    N = []
    for k, d in sorted(e.groupby("k"), key=lambda t: t[0]):
        N.append([disp[k], int(gbn[k]), [v for a, pl in sorted((S.get(a, a), pl) for a, pl in zip(d.area, d.POPULATED_PLACE)) for v in (ai[a], pi.get(pl, -1))]])
    json.dump({"streets": len(e), "gb": len(g), "asOf": "October 2026", "areas": areas, "area": {S.get(a, a): A[a] for a in A}, "places": places, "names": N},
              open("data/streetnames/lookup-2026-12.json", "w"), ensure_ascii=False, separators=(",", ":"))
    ech[["NAME1", "area", "POPULATED_PLACE", "GEOMETRY_X", "GEOMETRY_Y", "ID"]].sort_values(["area", "NAME1"]).to_csv("data/streetnames/essex-chases-2026-12.csv", index=False)
