"""Recount for the 1 Jan 2027 weekend feature (New Year health check: smoking, exercise, weight and alcohol by Essex
council area). Reads the raw OHID Fingertips files on the branch health-snapshot and writes data/health/essex-2027.json
(the look-up's data) and prints every figure used in the story. Usage: python3 health_recount_2027_01.py RAWDIR"""
import json, os, sys
import pandas as pd
RAW = sys.argv[1]
AREAS = ["Basildon", "Braintree", "Brentwood", "Castle Point", "Chelmsford", "Colchester", "Epping Forest", "Harlow",
         "Maldon", "Rochford", "Southend-on-Sea", "Tendring", "Thurrock", "Uttlesford"]
SHOW = {"Southend-on-Sea": "Southend"}
COUNCIL = {"Basildon": "Basildon Council", "Braintree": "Braintree District Council", "Brentwood": "Brentwood Borough Council",
           "Castle Point": "Castle Point Borough Council", "Chelmsford": "Chelmsford City Council", "Colchester": "Colchester City Council",
           "Epping Forest": "Epping Forest District Council", "Harlow": "Harlow Council", "Maldon": "Maldon District Council",
           "Rochford": "Rochford District Council", "Southend-on-Sea": "Southend City Council", "Tendring": "Tendring District Council",
           "Thurrock": "Thurrock Council", "Uttlesford": "Uttlesford District Council"}
CMP = {"Better": "better", "Worse": "worse", "Similar": "similar"}

def load(ind, age):
    fr = []
    for at in (501, 502):
        p = os.path.join(RAW, f"ft_data_{ind}_at{at}.csv")
        if os.path.exists(p):
            d = pd.read_csv(p, low_memory=False)
            d = d[(d["Sex"] == "Persons") & (d["Category Type"].isna())]
            if age: d = d[d["Age"] == age]
            fr.append(d)
    d = pd.concat(fr).drop_duplicates(["Area Name", "Time period"])
    return d

def row(d, area, per):
    r = d[(d["Area Name"] == area) & (d["Time period"] == per)]
    if r.empty: return None
    r = r.iloc[0]
    out = {"v": round(float(r["Value"]), 1), "lo": round(float(r["Lower CI 95.0 limit"]), 1), "hi": round(float(r["Upper CI 95.0 limit"]), 1),
           "cmp": CMP.get(str(r["Compared to England value or percentiles"]), "")}
    if pd.notna(r["Count"]): out["count"] = int(round(float(r["Count"])))
    if pd.notna(r["Value note"]): out["note"] = str(r["Value note"])
    return out

SM = load(92443, "18+ yrs"); AC = load(93014, "19+ yrs"); IN = load(93015, "19+ yrs"); OW = load(93088, "18+ yrs"); AL = load(93764, None)
POOL = ["2019 - 21", "2020 - 22", "2021 - 23", "2022 - 24", "2023 - 25"]
YRS = ["2015/16", "2016/17", "2017/18", "2018/19", "2019/20", "2020/21", "2021/22", "2022/23", "2023/24", "2024/25"]
def block(area):
    b = {"smoke": row(SM, area, "2023 - 25"), "smoke1921": row(SM, area, "2019 - 21"),
         "smokeTrend": {p.replace(" - ", " to 20"): row(SM, area, p)["v"] for p in POOL if row(SM, area, p)},
         "active": row(AC, area, "2024/25"), "inactive": row(IN, area, "2024/25"), "overweight": row(OW, area, "2024/25"),
         "alcohol": row(AL, area, "2024/25"),
         "inactiveTrend": {y: row(IN, area, y)["v"] for y in YRS if row(IN, area, y)},
         "overweightTrend": {y: row(OW, area, y)["v"] for y in YRS if row(OW, area, y)}}
    return b
D = {"asOfLabel": "smoking 2023 to 2025; activity and weight November 2024 to November 2025; alcohol admissions April 2024 to March 2025",
     "source": "The Seax analysis of Office for Health Improvement and Disparities (OHID) Fingertips data: ONS Annual Population Survey smoking prevalence, Sport England Active Lives Adult Survey and NHS hospital admissions, Open Government Licence",
     "england": block("England"), "essexCC": block("Essex"), "areas": {}}
for a in AREAS:
    b = block(a); b["council"] = COUNCIL[a]; D["areas"][SHOW.get(a, a)] = b
# ranks (1 = highest value)
for key in ("smoke", "inactive", "overweight", "alcohol"):
    order = sorted(D["areas"], key=lambda k: -D["areas"][k][key]["v"])
    for i, k in enumerate(order): D["areas"][k][key + "Rank"] = i + 1
HELP = {"essex": {"name": "Essex Wellbeing Service", "text": "Free support to stop smoking from Essex County Council's Essex Wellbeing Service, including a coach, an online course and nicotine replacement therapy.", "url": "https://www.essexwellbeingservice.co.uk/support/stop-smoking"},
        "Southend": {"name": "Southend Stop Smoking Service", "text": "A free 12-week programme, face to face or by phone, for anyone 16 or over who lives, works or has a GP in Southend. Call 0333 005 0095.", "url": "https://southend.everyonehealth.co.uk/services/stop-smoking-service/"},
        "Thurrock": {"name": "Thurrock Council's Stop Smoking Service", "text": "Free one-to-one support, with nicotine replacement, vape kits or medication where available. Call 0800 292 2299.", "url": "https://www.thurrock.gov.uk/help-to-stop-smoking/stopping-smoking"}}
for k in D["areas"]: D["areas"][k]["help"] = HELP.get(k, HELP["essex"])
os.makedirs("data/health", exist_ok=True)
json.dump(D, open("data/health/essex-2027.json", "w"), ensure_ascii=False, separators=(",", ":"))

A = D["areas"]; E = D["england"]; C = D["essexCC"]
print("ENGLAND", {k: E[k]["v"] for k in ("smoke", "smoke1921", "active", "inactive", "overweight", "alcohol")})
print("ESSEX CC", {k: (C[k]["v"], C[k]["cmp"]) for k in ("smoke", "smoke1921", "active", "inactive", "overweight", "alcohol")})
print("\n%-14s %6s %6s %-7s %6s %-7s %6s %-7s %6s %-7s %5s %-7s" % ("area", "sm1921", "sm2325", "cmp", "inact", "cmp", "active", "cmp", "ovwt", "cmp", "alc", "cmp"))
for k, a in sorted(A.items(), key=lambda kv: -kv[1]["smoke"]["v"]):
    print("%-14s %6.1f %6.1f %-7s %6.1f %-7s %6.1f %-7s %6.1f %-7s %5.0f %-7s" % (k, a["smoke1921"]["v"], a["smoke"]["v"], a["smoke"]["cmp"], a["inactive"]["v"], a["inactive"]["cmp"],
          a["active"]["v"], a["active"]["cmp"], a["overweight"]["v"], a["overweight"]["cmp"], a["alcohol"]["v"], a["alcohol"]["cmp"]))
fell = [k for k, a in A.items() if a["smoke"]["v"] < a["smoke1921"]["v"]]
print("\nsmoking fell 2019-21 to 2023-25 in", len(fell), "areas; rose in", [k for k in A if k not in fell])
for k, a in A.items(): print("  change", k, round(a["smoke"]["v"] - a["smoke1921"]["v"], 1))
def who(key, c): return [k for k, a in A.items() if a[key]["cmp"] == c]
for key in ("smoke", "inactive", "active", "overweight", "alcohol"):
    print(key, "worse:", who(key, "worse"), "better:", who(key, "better"))
w3 = [k for k in A if all(A[k][x]["cmp"] == "worse" for x in ("smoke", "inactive", "overweight"))]
b3 = [k for k in A if all(A[k][x]["cmp"] == "better" for x in ("smoke", "inactive", "overweight"))]
print("worse on all three (smoke, inactive, overweight):", w3, " better on all three:", b3)
print("one in N: Thurrock smoke", round(100 / A["Thurrock"]["smoke"]["v"], 1), "Brentwood", round(100 / A["Brentwood"]["smoke"]["v"], 1), "Rochford", round(100 / A["Rochford"]["smoke"]["v"], 1))
print("overweight highest", max(A, key=lambda k: A[k]["overweight"]["v"]), "lowest", min(A, key=lambda k: A[k]["overweight"]["v"]))
print("inactive highest", max(A, key=lambda k: A[k]["inactive"]["v"]), "lowest", min(A, key=lambda k: A[k]["inactive"]["v"]))
print("alcohol highest", max(A, key=lambda k: A[k]["alcohol"]["v"]), "lowest", min(A, key=lambda k: A[k]["alcohol"]["v"]))
print("Tendring alcohol", A["Tendring"]["alcohol"], "Thurrock alcohol", A["Thurrock"]["alcohol"])
print("smoke notes", {k: a["smoke"].get("note") for k, a in A.items() if a["smoke"].get("note")})
print("Essex CC smoke trend", C["smokeTrend"], "England", E["smokeTrend"])
