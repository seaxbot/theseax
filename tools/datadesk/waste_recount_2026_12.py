# Recount for the 25 Dec 2026 weekend feature on Essex recycling and fly-tipping. Every figure in the story is computed
# here straight from Defra's raw spreadsheets (snapshot branch "waste-snapshot", made by tools/datadesk/waste_snapshot.py):
#   LA_and_Regional_Spreadsheet_2024-25.ods (Table 1 tonnages, Table 3 indicators, Table 3b England rate)
#   Flytipping_incidents_and_actions_taken__reported_by_LAs_in_England__2012-13_to_2024-25v2.ods (LA incidents)
# Usage (repo root): python3 tools/datadesk/waste_recount_2026_12.py /tmp/waste-snap
# Writes data/waste/essex-2026.json (look-up and charts) and prints every figure with a check label.
import csv, json, os, sys
SNAP = sys.argv[1] if len(sys.argv) > 1 else "/tmp/waste-snap"
C = os.path.join(SNAP, "csv")
def rows(name):
    return list(csv.reader(open(os.path.join(C, name), encoding="utf-8")))
LA = "lacw_LA_and_Regional_Spreadsheet_2024-25__"
FLY = "fly_Flytipping_incidents_and_actions_taken__reported_by_LAs_in_England__2012-13_to_2024-25v2__LA_incidents.csv"

AREAS = {  # our name: (Defra LACW name, ONS code, council name as it calls itself)
    "Basildon": ("Basildon District Council", "E07000066", "Basildon Council"),
    "Braintree": ("Braintree District Council", "E07000067", "Braintree District Council"),
    "Brentwood": ("Brentwood Borough Council", "E07000068", "Brentwood Borough Council"),
    "Castle Point": ("Castle Point Borough Council", "E07000069", "Castle Point Borough Council"),
    "Chelmsford": ("Chelmsford Borough Council", "E07000070", "Chelmsford City Council"),
    "Colchester": ("Colchester Borough Council", "E07000071", "Colchester City Council"),
    "Epping Forest": ("Epping Forest Borough Council", "E07000072", "Epping Forest District Council"),
    "Harlow": ("Harlow District Council", "E07000073", "Harlow Council"),
    "Maldon": ("Maldon District Council", "E07000074", "Maldon District Council"),
    "Rochford": ("Rochford District Council", "E07000075", "Rochford District Council"),
    "Southend": ("Southend-on-Sea Borough Council", "E06000033", "Southend City Council"),
    "Tendring": ("Tendring District Council", "E07000076", "Tendring District Council"),
    "Thurrock": ("Thurrock Council", "E06000034", "Thurrock Council"),
    "Uttlesford": ("Uttlesford District Council", "E07000077", "Uttlesford District Council"),
}
UNITARY = {"Southend", "Thurrock"}
chk = {}
def num(x):
    x = str(x).replace(",", "").strip()
    try: return float(x)
    except ValueError: return None

# ---- Table 3: recycling rate (Ex NI192), residual kg per household (Ex NI191), waste per person, 2010-11 to 2024-25
t3 = rows(LA + "Table_3.csv")
hdr = t3[3]
assert hdr[4] == "Authority" and "NI192" in hdr[7] and "NI191" in hdr[6], hdr
T3 = {}
for r in t3[4:]:
    if len(r) > 9 and r[0][:2] == "20":
        T3[(r[0], r[4])] = {"type": r[5], "residual": num(r[6]), "rate": num(r[7]), "perPerson": num(r[9])}
YEARS = sorted({k[0] for k in T3})
print("years", YEARS[0], "to", YEARS[-1])

# ---- Table 1: tonnages (to build Greater Essex totals from the disposal and unitary authorities)
t1 = rows(LA + "Table_1.csv"); h1 = t1[3]
iT = h1.index("Household - total waste (tonnes)"); iR = h1.index("Household - waste sent for recycling-composting-reuse (tonnes)")
iRej = [i for i, h in enumerate(h1) if h.startswith("Household - estimated rejects")][0]
T1 = {}
for r in t1[4:]:
    if len(r) > iR and r[0][:2] == "20":
        T1[(r[0], r[4])] = {"total": num(r[iT]), "rec": num(r[iR]), "rej": num(r[iRej]), "type": r[5]}
GE = ["Essex County Council", "Southend-on-Sea Borough Council", "Thurrock Council"]
ge = {}
for y in YEARS:
    if all((y, a) in T1 for a in GE):
        tot = sum(T1[(y, a)]["total"] for a in GE); rec = sum(T1[(y, a)]["rec"] for a in GE)
        ge[y] = {"total": tot, "rec": rec, "rate": rec / tot}
# check: Table 1 tonnages reproduce Table 3 rates for the county council
for y in ("2014-15", "2023-24", "2024-25"):
    a = T1[(y, "Essex County Council")]
    chk[f"ECC rate from tonnes {y}"] = round(a["rec"] / a["total"], 4)
    chk[f"ECC rate Table 3 {y}"] = T3[(y, "Essex County Council")]["rate"]
for y in sorted(ge): print("Greater Essex", y, round(ge[y]["rate"] * 100, 1), "% of", int(ge[y]["total"]), "t")
chk["Greater Essex rate 2024-25 %"] = round(ge["2024-25"]["rate"] * 100, 1)
chk["Greater Essex rate 2023-24 %"] = round(ge["2023-24"]["rate"] * 100, 1)
chk["Greater Essex rate 2014-15 %"] = round(ge["2014-15"]["rate"] * 100, 1)
chk["Greater Essex household waste 2024-25 tonnes"] = int(round(ge["2024-25"]["total"]))
chk["Greater Essex recycled 2024-25 tonnes"] = int(round(ge["2024-25"]["rec"]))
chk["Greater Essex not recycled 2024-25 tonnes"] = int(round(ge["2024-25"]["total"] - ge["2024-25"]["rec"]))
peak = max(ge, key=lambda y: ge[y]["rate"]); chk["Greater Essex peak year"] = (peak, round(ge[peak]["rate"] * 100, 1))

# ---- England household recycling rate (Table 3b row "Household recycling rate"?)
t3b = rows(LA + "Table_3b.csv")
eng = {}
for r in t3b:
    if r and r[0].strip() == "Household waste recycling rate":
        yrs = t3b[4][1:]
        for y, v in zip(yrs, r[1:]):
            if num(v) is not None: eng[y.replace("/", "-")] = num(v)
        print("Table 3b row:", r[0]); break
# England from Table 3 too, if present
for k in T3:
    if k[1].lower() == "england": print("England in T3", k)
chk["England rate 2024-25 (Table 3b)"] = eng.get("2024-25"); chk["England rate 2023-24 (Table 3b)"] = eng.get("2023-24"); chk["England rate 2014-15 (Table 3b)"] = eng.get("2014-15")

# ---- Areas
A = {}
for nm, (dn, code, council) in AREAS.items():
    cur = T3[("2024-25", dn)]; prev = T3[("2023-24", dn)]; dec = T3[("2014-15", dn)]
    trend = {y[:4] + "/" + y[5:]: round(T3[(y, dn)]["rate"] * 100, 1) for y in YEARS if (y, dn) in T3 and T3[(y, dn)]["rate"] is not None}
    A[nm] = {"council": council, "unitary": nm in UNITARY, "rate": round(cur["rate"] * 100, 1), "rate2324": round(prev["rate"] * 100, 1),
             "rate1415": round(dec["rate"] * 100, 1), "residual": cur["residual"], "residual2324": prev["residual"], "residual1415": dec["residual"],
             "perPerson": cur["perPerson"], "trend": trend}
    A[nm]["chg1yr"] = round(A[nm]["rate"] - A[nm]["rate2324"], 1)
    A[nm]["chg10yr"] = round(A[nm]["rate"] - A[nm]["rate1415"], 1)
for i, nm in enumerate(sorted(A, key=lambda n: -A[n]["rate"])): A[nm]["rank"] = i + 1
for i, nm in enumerate(sorted(A, key=lambda n: -A[n]["residual"])): A[nm]["residualRank"] = i + 1
ECC = {y: T3[(y, "Essex County Council")] for y in YEARS if (y, "Essex County Council") in T3}

# ---- Fly-tipping
fr = rows(FLY); fh = fr[8]
iTot = fh.index("Total Incidents"); iPop = [i for i, h in enumerate(fh) if h.strip() == "Mid population estimates"][0]
iPer = fh.index("Incidents per 1,000 people"); iCost = fh.index("Total Incidents Clearance Costs (£)"); iHwy = fh.index("Highway Incidents")
iHH = fh.index("Black Bags - Household Incidents"); iOHH = fh.index("Other Household Waste Incidents")
iSmall = fh.index("Car Boot or Less Incidents"); iSB = fh.index("Single Black Bag Incidents"); iSI = fh.index("Single Item Incidents")
F = {}; engF = {}
for r in fr[9:]:
    if len(r) > iPer and r[0][:2] == "20" and r[1] == "*Total" and r[3] == "*Total England":
        chk["England fly-tips " + r[0] + " (Defra total row)"] = int(num(r[iTot]))
    if len(r) > iPer and r[0][:2] == "20" and r[1][:3] in ("E06", "E07", "E08", "E09"):
        F[(r[0], r[1])] = {"inc": num(r[iTot]), "pop": num(r[iPop]), "per": num(r[iPer]), "cost": num(r[iCost]), "hwy": num(r[iHwy]),
                           "hh": (num(r[iHH]) or 0) + (num(r[iOHH]) or 0), "small": sum((num(r[j]) or 0) for j in (iSB, iSI, iSmall)), "name": r[2]}
        engF.setdefault(r[0], [0, 0]); engF[r[0]][0] += num(r[iTot]) or 0; engF[r[0]][1] += num(r[iPop]) or 0
for nm, (dn, code, council) in AREAS.items():
    c = F[("2024-25", code)]; p = F[("2023-24", code)]
    A[nm]["fly"] = int(c["inc"]); A[nm]["fly2324"] = int(p["inc"]); A[nm]["flyPer1000"] = round(c["inc"] / c["pop"] * 1000, 1)
    A[nm]["flyPer1000Defra"] = c["per"]; A[nm]["pop"] = int(c["pop"])
    A[nm]["flyHwyPct"] = round(c["hwy"] / c["inc"] * 100) if c["inc"] else 0
    A[nm]["flyHHPct"] = round(c["hh"] / c["inc"] * 100) if c["inc"] else 0
    A[nm]["flyTrend"] = {y[:4] + "/" + y[5:]: int(F[(y, code)]["inc"]) for y in sorted({k[0] for k in F}) if (y, code) in F and F[(y, code)]["inc"] is not None}
for i, nm in enumerate(sorted(A, key=lambda n: -A[n]["flyPer1000"])): A[nm]["flyRank"] = i + 1
essF = sum(A[n]["fly"] for n in A); essF2 = sum(A[n]["fly2324"] for n in A); essPop = sum(A[n]["pop"] for n in A)
chk["Essex fly-tips 2024-25"] = essF; chk["Essex fly-tips 2023-24"] = essF2; chk["Essex fly-tip change %"] = round((essF / essF2 - 1) * 100, 1)
chk["Essex fly-tips per 1,000"] = round(essF / essPop * 1000, 1)
chk["England fly-tips 2024-25 (sum of LAs)"] = int(engF["2024-25"][0]); chk["England fly-tips 2023-24 (sum of LAs)"] = int(engF["2023-24"][0])
chk["England per 1,000 (sum of LAs)"] = round(engF["2024-25"][0] / engF["2024-25"][1] * 1000, 1)
chk["Essex fly-tips 5yr"] = {y: sum(F[(y, AREAS[n][1])]["inc"] for n in A) for y in sorted({k[0] for k in F})[-6:]}

# ---- Print area table
print("\nArea, rate 24/25, 23/24, 14/15, chg1, chg10, rank, residual kg/hh, fly, fly23/24, fly per 1000 (ours/Defra), fly rank")
for nm in sorted(A, key=lambda n: A[n]["rank"]):
    a = A[nm]
    print(f"{nm:14} {a['rate']:5} {a['rate2324']:5} {a['rate1415']:5} {a['chg1yr']:+5} {a['chg10yr']:+6} #{a['rank']:<3} {a['residual']:6} {a['fly']:6} {a['fly2324']:6} {a['flyPer1000']:5}/{a['flyPer1000Defra']} #{a['flyRank']}")
print("\nECC (whole county council area, incl. recycling centres):", {y: round(ECC[y]["rate"] * 100, 1) for y in ("2014-15", "2023-24", "2024-25")}, "residual", ECC["2024-25"]["residual"])
fell10 = [n for n in A if A[n]["chg10yr"] < 0]; rose10 = [n for n in A if A[n]["chg10yr"] > 0]
fell1 = [n for n in A if A[n]["chg1yr"] < 0]; rose1 = [n for n in A if A[n]["chg1yr"] > 0]
chk["areas lower than 2014-15"] = sorted(fell10); chk["areas higher than 2014-15"] = sorted(rose10)
chk["areas fell on year"] = sorted(fell1); chk["areas rose on year"] = sorted(rose1)
chk["areas above England 2024-25"] = sorted(n for n in A if A[n]["rate"] > eng["2024-25"] * 100)
chk["areas at or above 50%"] = sorted(n for n in A if A[n]["rate"] >= 50)
for k, v in chk.items(): print("CHECK", k, "=", v)

out = {"asOf": "2024-25", "asOfLabel": "April 2024 to March 2025",
       "source": "The Seax analysis of Defra local authority collected waste statistics 2024/25 (published 31 March 2026) and fly-tipping statistics 2024/25 (published 25 February 2026), Open Government Licence",
       "notes": ["For the 12 district councils, the recycling rate covers the household waste their own crews collect; waste taken to Essex County Council's recycling centres is counted by the county council, whose rate for the whole county council area is shown for comparison.",
                 "Southend and Thurrock run their own recycling centres, so their figures include them."],
       "essexCC": {"rate": round(ECC["2024-25"]["rate"] * 100, 1), "rate2324": round(ECC["2023-24"]["rate"] * 100, 1), "rate1415": round(ECC["2014-15"]["rate"] * 100, 1), "residual": ECC["2024-25"]["residual"]},
       "greaterEssex": {"rate": chk["Greater Essex rate 2024-25 %"], "rate2324": chk["Greater Essex rate 2023-24 %"], "rate1415": chk["Greater Essex rate 2014-15 %"],
                        "trend": {y[:4] + "/" + y[5:]: round(ge[y]["rate"] * 100, 1) for y in sorted(ge)}, "tonnes": chk["Greater Essex household waste 2024-25 tonnes"], "recycled": chk["Greater Essex recycled 2024-25 tonnes"]},
       "england": {"rate": round(eng["2024-25"] * 100, 1), "rate2324": round(eng["2023-24"] * 100, 1), "trend": {y[:4] + "/" + y[5:]: round(v * 100, 1) for y, v in eng.items() if y >= "2010-11"},
                   "flyPer1000": chk["England per 1,000 (sum of LAs)"]},
       "essexFly": {"incidents": essF, "incidents2324": essF2, "per1000": chk["Essex fly-tips per 1,000"]},
       "areas": A}
os.makedirs("data/waste", exist_ok=True)
json.dump(out, open("data/waste/essex-2026.json", "w"), indent=1)
print("wrote data/waste/essex-2026.json")

# ---- extra checks used in the copy
ys = sorted({k[0] for k in F})
tot = {y: sum(F[(y, AREAS[n][1])]["inc"] for n in A if (y, AREAS[n][1]) in F and F[(y, AREAS[n][1])]["inc"] is not None) for y in ys}
miss = {y: [n for n in A if (y, AREAS[n][1]) not in F or F[(y, AREAS[n][1])]["inc"] is None] for y in ys}
print("CHECK Essex fly-tips by year (areas missing)", {y: (int(tot[y]), miss[y]) for y in ys})
full = [y for y in ys if not miss[y]]
print("CHECK highest full year", max(full, key=lambda y: tot[y]), "of", full[0], "to", full[-1])
print("CHECK biggest 10yr falls", sorted(((A[n]["chg10yr"], n) for n in A))[:3])
print("CHECK biggest 10yr rises", sorted(((A[n]["chg10yr"], n) for n in A))[-3:])
print("CHECK biggest 1yr rises", sorted(((A[n]["chg1yr"], n) for n in A))[-3:])
print("CHECK residual extremes", sorted(((A[n]["residual"], n) for n in A))[:2], sorted(((A[n]["residual"], n) for n in A))[-3:])
print("CHECK fly per 1000 top", sorted(((A[n]["flyPer1000"], n) for n in A))[-4:], "bottom", sorted(((A[n]["flyPer1000"], n) for n in A))[:3])
print("CHECK fly change by area", {n: A[n]["fly"] - A[n]["fly2324"] for n in A})
print("CHECK Colchester fly ratio", round(A["Colchester"]["fly"] / A["Colchester"]["fly2324"], 2))
print("CHECK Essex fly ex Colchester change %", round(((essF - A["Colchester"]["fly"]) / (essF2 - A["Colchester"]["fly2324"]) - 1) * 100, 1))
print("CHECK England fly change % (Defra rows)", round((chk["England fly-tips 2024-25 (Defra total row)"] / chk["England fly-tips 2023-24 (Defra total row)"] - 1) * 100, 1))
print("CHECK GE recycled share 'out of every 100 kg'", round(ge["2024-25"]["rec"] / ge["2024-25"]["total"] * 100))
print("CHECK unitary rates", {n: A[n]["rate"] for n in UNITARY})

# ---- second method: every area's rate recomputed from Table 1 tonnages (recycled / total household waste)
for nm, (dn, code, council) in AREAS.items():
    for y in ("2014-15", "2023-24", "2024-25"):
        t = T1[(y, dn)]; r2 = round(t["rec"] / t["total"] * 100, 1)
        r3 = round(T3[(y, dn)]["rate"] * 100, 1)
        if abs(r2 - r3) > 0.06: print("MISMATCH", nm, y, r2, r3)
print("CHECK Table 1 tonnage recompute done (no MISMATCH lines means it agrees with Table 3)")
allr = sorted(((v["rate"], k[1]) for k, v in T3.items() if k[0] == "2024-25" and v["rate"] is not None), reverse=True)
print("CHECK authorities with a 2024-25 rate", len(allr))
for nm, (dn, code, council) in AREAS.items():
    A_r = [i for i, (r, n) in enumerate(allr) if n == dn][0] + 1
    print("CHECK England rank (all authority types, ties not merged)", nm, A_r)
print("CHECK ECC England rank", [i for i, (r, n) in enumerate(allr) if n == "Essex County Council"][0] + 1)
