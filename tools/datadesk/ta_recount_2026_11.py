"""Recount for The Seax's temporary accommodation analysis (29 Nov 2026). Computes every figure in the story straight
from the raw MHCLG tables saved in data/sources/homelessness-2026-11/ (detailed local authority tables for April to
June 2026, January to March 2026 revised and April to June 2025 revised, converted sheet by sheet to CSV by
.github/workflows/oneoff-ta.yml; SHA256.txt holds the checksums of the three official files).
Run from the repo root: python3 tools/datadesk/ta_recount_2026_11.py  (writes data/homelessness/essex-2026-06.json)"""
import csv, json, re, os
D = "data/sources/homelessness-2026-11/"
ESSEX = ["Basildon", "Braintree", "Brentwood", "Castle Point", "Chelmsford", "Colchester", "Epping Forest", "Harlow",
         "Maldon", "Rochford", "Tendring", "Uttlesford", "Southend-on-Sea", "Thurrock"]
def rows(f):
    return [[c.strip() for c in r] for r in csv.reader(open(D + f, encoding="utf-8"))]
def by_name(f, compact=False):
    out = {}
    for r in rows(f):
        if len(r) > 6 and r[1] and (re.match(r"E\d{8}$", r[0]) or r[1] in ("Rest of England",)):
            out[r[1]] = [c for c in r if c != ""] if compact else r
    return out
def num(x):
    return float(x) if re.match(r"^-?[\d.]+$", str(x)) else None
T26, T25, T26Q1 = by_name("2026q2_TA1.csv"), by_name("2025q2_TA1.csv", True), by_name("2026q1_TA1.csv")
A26, A26Q1 = by_name("2026q2_A1.csv"), by_name("2026q1_A1.csv")
T7, T8 = by_name("2026q2_TA7.csv"), by_name("2026q2_TA8.csv")
areas = {}
for n in ESSEX:
    a, b = T26[n], T25[n]
    d = {"hh25": int(b[2]), "ch25": int(b[6]), "rate25": round(float(b[4]), 2), "fam25": int(b[5])}
    if num(a[2]) is None:
        d["missing"] = True
        d["mark"] = a[2]
        d["everyTable"] = all(num(by_name("2026q2_%s.csv" % t)[n][2]) is None for t in ("TA1", "TA2", "TA3", "TA8"))
        d["a1_2026q2"] = A26[n][2]
        d["ta_2026q1"] = T26Q1[n][2]; d["ch_2026q1"] = T26Q1[n][6]; d["a1_2026q1"] = A26Q1[n][2]
    else:
        d.update({"hh26": int(a[2]), "fam26": int(a[5]), "ch26": int(a[6]), "rate26": round(float(a[4]), 2),
                  "bnb": int(a[7]), "bnbFam": a[8], "bnbFam6wk": a[9], "nightly": int(a[12]), "nightlyFam": int(a[13]),
                  "stock": int(a[18]), "under1": int(T8[n][3]), "under5": sum(int(x) for x in T8[n][3:8]), "u18": int(T8[n][2]),
                  "ages": [int(x) for x in T8[n][3:21]],
                  "stayNightlyMedian": num(T7[n][8]), "stayStockMedian": num(T7[n][6])})
    areas[n] = d
have = [n for n in ESSEX if not areas[n].get("missing")]
tot = {k: sum(areas[n][k] for n in have) for k in ("hh25", "hh26", "ch25", "ch26", "fam26", "under1", "under5", "u18", "nightly", "bnb")}
tot["ages"] = [sum(areas[n]["ages"][i] for n in have) for i in range(18)]
# every council in England with a figure, ranked by households in temporary accommodation per 1,000 households
las = [(r[1], r[0], float(r[4]), int(r[2]), int(r[6]) if r[6].isdigit() else None) for r in T26.values() if re.match(r"E0[6789]", r[0]) and num(r[2]) is not None]
allc = [r[1] for r in T26.values() if re.match(r"E0[6789]", r[0])]
nl = sorted([x for x in las if not x[1].startswith("E09")], key=lambda x: -x[2])
nlc = sorted([x for x in nl if x[4] is not None], key=lambda x: -x[4])
for n in have:
    areas[n]["rankOutsideLondon"] = [x[0] for x in nl].index(n) + 1
    areas[n]["childRankOutsideLondon"] = [x[0] for x in nlc].index(n) + 1
    areas[n]["rankEngland"] = [x[0] for x in sorted(las, key=lambda x: -x[2])].index(n) + 1
reg = {k: {"hh": int(T26[k][2]), "rate": round(float(T26[k][4]), 2), "ch": int(T26[k][6]), "bnbFam": int(T26[k][8]), "bnbFam6wk": int(T26[k][9])}
       for k in ("ENGLAND", "London", "Rest of England", "East of England", "North East", "South East")}
reg25 = {k: {"hh": int(T25[k][2]), "ch": int(T25[k][6])} for k in ("ENGLAND", "East of England")}
out = {"date": "2026-06-30", "source": "MHCLG, Statutory homelessness in England: April to June 2026, detailed local authority tables (published 26 November 2026), tables TA1, TA7, TA8 and A1; April to June 2025 revised and January to March 2026 revised tables for comparison",
       "areas": areas, "essex12": tot, "reporting": have, "regions": reg, "regions2025": reg25,
       "councilsEngland": len(allc), "councilsWithFigures": len(las), "councilsMissing": sorted(set(allc) - set(x[0] for x in las)),
       "outsideLondon": len(nl), "outsideLondonAboveEngland": sum(1 for x in nl if x[2] > float(T26["ENGLAND"][4])),
       "topOutsideLondon": [[x[0], round(x[2], 1)] for x in nl[:15]]}
os.makedirs("data/homelessness", exist_ok=True)
json.dump(out, open("data/homelessness/essex-2026-06.json", "w"), indent=1, ensure_ascii=False)
p = lambda a, b: "%+.1f%%" % ((a - b) / b * 100)
print("12 councils: children", tot["ch25"], "->", tot["ch26"], p(tot["ch26"], tot["ch25"]), "| households", tot["hh25"], "->", tot["hh26"], p(tot["hh26"], tot["hh25"]))
print("families", tot["fam26"], "under 5", tot["under5"], "under 1", tot["under1"], "TA8 under 18", tot["u18"], "nightly", tot["nightly"], "B&B", tot["bnb"])
print("England children", reg25["ENGLAND"]["ch"], "->", reg["ENGLAND"]["ch"], p(reg["ENGLAND"]["ch"], reg25["ENGLAND"]["ch"]), "East", reg25["East of England"]["ch"], "->", reg["East of England"]["ch"], p(reg["East of England"]["ch"], reg25["East of England"]["ch"]))
print("share of East of England children in the 12:", "%.1f%%" % (tot["ch26"] / reg["East of England"]["ch"] * 100))
for n in ESSEX:
    a = areas[n]
    if a.get("missing"):
        print(n, "MISSING", a["mark"], "every TA table:", a["everyTable"], "| A1 Apr-Jun 2026:", a["a1_2026q2"], "| 31 Mar 2026 TA:", a["ta_2026q1"], "children", a["ch_2026q1"], "A1 Jan-Mar:", a["a1_2026q1"], "| June 2025:", a["hh25"], a["ch25"], a["rate25"])
    else:
        print("%-16s hh %4d->%4d %7s ch %4d->%4d %7s rate %.1f rankOL %3d chRankOL %3d u5 %3d u1 %2d B&Bfam %s >6wk %s nightly %d med %s stock %d med %s" % (n, a["hh25"], a["hh26"], p(a["hh26"], a["hh25"]), a["ch25"], a["ch26"], p(a["ch26"], a["ch25"]), a["rate26"], a["rankOutsideLondon"], a["childRankOutsideLondon"], a["under5"], a["under1"], a["bnbFam"], a["bnbFam6wk"], a["nightly"], a["stayNightlyMedian"], a["stock"], a["stayStockMedian"]))
print("regions", reg); print("councils", out["councilsEngland"], out["councilsWithFigures"], out["councilsMissing"]); print("outside London", out["outsideLondon"], "above England rate", out["outsideLondonAboveEngland"]); print(out["topOutsideLondon"]); print("ages", tot["ages"])
