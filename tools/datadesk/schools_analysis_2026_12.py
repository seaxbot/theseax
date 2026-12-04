# Weekend feature, 4 Dec 2026 (owner: "pegged to the Times thing but yes across all"): every state secondary's 2026 GCSE
# results in Essex, Southend and Thurrock, from DfE Key stage 4 performance 2025/26 (provisional, published 15 Oct 2026,
# updated 17 Nov 2026). Raw files: branch "schools-snapshot" (tools/datadesk/schools_snapshot.py). Writes
# data/schools/essex-gcse-2026.json for the charts and the look-up. Usage: python3 tools/datadesk/schools_analysis_2026_12.py RAWDIR
import csv, json, sys, re
R = sys.argv[1]
def num(x):
    try: return float(x)
    except: return None
DIS = ["Basildon","Braintree","Brentwood","Castle Point","Chelmsford","Colchester","Epping Forest","Harlow","Maldon","Rochford","Tendring","Uttlesford","Southend-on-Sea","Thurrock"]
out = {"source": "Department for Education, Key stage 4 performance 2025/26 (provisional), Explore Education Statistics, published 15 October 2026",
       "year": "2026", "districts": {}, "england": {}, "las": {}, "schools": []}
for r in csv.DictReader(open(f"{R}/ks4_district.csv")):
    if r["time_period"] != "202526" or r["breakdown_topic"] != "Total" or r["establishment_type_group"] != "All state-funded": continue
    key = "home" if r["geography_basis"] == "Pupil residency" else "school"
    if r["geographic_level"] == "National":
        out["england"][key] = {"pupils": int(r["pupil_count"]), "a8": num(r["attainment8_average"]), "em5": num(r["engmath_95_percent"]), "em7": num(r["engmath_97_percent"]), "em4": num(r["engmath_94_percent"])}
    elif r["lad_name"] in DIS:
        out["districts"].setdefault(r["lad_name"], {})[key] = {"pupils": int(r["pupil_count"]), "a8": num(r["attainment8_average"]), "em5": num(r["engmath_95_percent"]),
            "em5n": int(r["engmath_95_total"]), "em7": num(r["engmath_97_percent"]), "em4": num(r["engmath_94_percent"]), "schools": int(r["school_count"])}
for r in csv.DictReader(open(f"{R}/ks4_la_by_type.csv")):
    if r["time_period"] != "202526" or r["establishment_type_group"] != "All state-funded": continue
    if r["la_name"] in ("Essex", "Southend-on-Sea", "Thurrock"):
        out["las"][r["la_name"]] = {"pupils": int(r["pupil_count"]), "schools": int(r["school_count"]), "a8": num(r["attainment8_average"]), "em5": num(r["engmath_95_percent"])}
    if r["geographic_level"] == "Regional" and r.get("region_name") == "East of England":
        out["eastOfEngland"] = {"a8": num(r["attainment8_average"]), "em5": num(r["engmath_95_percent"])}
INF = {(r["school_urn"], r["time_period"]): r for r in csv.DictReader(open(f"{R}/ks4_information.csv"))}
prev = {}
for r in csv.DictReader(open(f"{R}/ks4_performance.csv")):
    if r["breakdown_topic"] == "Total" and r["time_period"] == "202425": prev[r["school_urn"]] = r
for r in csv.DictReader(open(f"{R}/ks4_performance.csv")):
    if r["breakdown_topic"] != "Total" or r["time_period"] != "202526": continue
    et = r["establishment_type_group"]
    if "special" in et.lower() or "Independent" in et or "Non-maintained" in et: continue
    a8 = num(r["attainment8_average"])
    if a8 is None: continue
    i = INF.get((r["school_urn"], "202526"), {})
    addr = i.get("address", ""); pc = re.search(r"[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}$", addr.strip())
    p = prev.get(r["school_urn"])
    out["schools"].append({"urn": r["school_urn"], "name": r["school_name"], "la": r["la_name"], "address": addr, "postcode": pc.group(0) if pc else "",
        "pcon": i.get("pcon_name", ""), "selective": i.get("school_admission_type") == "Selective schools", "type": et, "sex": i.get("sex_policy", ""),
        "pupils": int(r["pupil_count"]), "a8": a8, "em5": num(r["engmath_95_percent"]), "em7": num(r["engmath_97_percent"]), "em4": num(r["engmath_94_percent"]),
        "a8_2025": num(p["attainment8_average"]) if p else None, "em5_2025": num(p["engmath_95_percent"]) if p else None})
out["schools"].sort(key=lambda s: -s["a8"])
json.dump(out, open("data/schools/essex-gcse-2026.json", "w"), ensure_ascii=False, indent=1)
S = out["schools"]; E = out["england"]["home"]; D = out["districts"]
print("schools", len(S), "selective", sum(s["selective"] for s in S), "England", E)
print("LAs", out["las"], "EoE", out.get("eastOfEngland"))
for d in sorted(D, key=lambda d: -D[d]["home"]["em5"]): print(f"{d:16} home em5 {D[d]['home']['em5']:5} a8 {D[d]['home']['a8']:5} pupils {D[d]['home']['pupils']:5} | school em5 {D[d]['school']['em5']}")
below = [d for d in D if D[d]["home"]["em5"] < E["em5"]]; print("below England em5 (home):", len(below), below)
ns = [s for s in S if not s["selective"]]
print("non-selective above England em5:", sum(1 for s in ns if s["em5"] is not None and s["em5"] > E["em5"]), "of", len(ns))
print("all schools above England em5:", sum(1 for s in S if s["em5"] is not None and s["em5"] > E["em5"]), "of", len(S))
print("pupils total", sum(s["pupils"] for s in S))
imp = sorted([s for s in S if s["a8_2025"]], key=lambda s: -(s["a8"] - s["a8_2025"]))
print("most improved a8:", [(s["name"], s["a8_2025"], s["a8"]) for s in imp[:5]])
