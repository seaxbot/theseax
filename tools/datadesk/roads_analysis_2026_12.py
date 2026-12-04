# Weekend feature, 4 Dec 2026: Essex road casualties 2021-2025 from the DfT STATS19 open data (branch roads-snapshot).
# Builds data/roads/essex-2025.json for the look-up and charts. Run: python3 tools/datadesk/roads_analysis_2026_12.py RAWDIR
# Scope: collisions recorded by Essex Police (police_force 42) inside the 14 Essex council areas. This matches DfT's own
# published totals for Essex, Southend and Thurrock (RAS0403); one Met Police collision near the Brentwood/Havering
# border that DfT counts under Havering is left out.
import csv, json, sys, collections as C
RAW = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/rawroads"
ES = {"E07000066": "Basildon", "E07000067": "Braintree", "E07000068": "Brentwood", "E07000069": "Castle Point",
      "E07000070": "Chelmsford", "E07000071": "Colchester", "E07000072": "Epping Forest", "E07000073": "Harlow",
      "E07000074": "Maldon", "E07000075": "Rochford", "E07000076": "Tendring", "E07000077": "Uttlesford",
      "E06000033": "Southend", "E06000034": "Thurrock"}
YEARS = ["2021", "2022", "2023", "2024", "2025"]
POP = {r["GEOGRAPHY_CODE"]: int(r["OBS_VALUE"]) for r in csv.DictReader(open(RAW + "/population-NM_2002_1.csv"))}
col = [r for r in csv.DictReader(open(RAW + "/collision-5yr.csv")) if r["police_force"] == "42" and r["local_authority_ons_district"] in ES]
CM = {r["collision_index"]: r for r in col}
cas = [c for c in csv.DictReader(open(RAW + "/casualty-5yr.csv")) if c["collision_index"] in CM]
def user(t):   # DfT road user groups as in RAS0403
    t = int(t)
    if t == 0: return "Walking"
    if t == 1: return "Cycling"
    if t in (2, 3, 4, 5, 23, 97, 103, 104, 105, 106): return "Motorbike"
    if t in (8, 9, 108, 109): return "Car"   # car and taxi occupants, as DfT counts "car occupant"
    return "Other"
def road(r):
    c, n = r["first_road_class"], r["first_road_number"]
    if c == "1" and n not in ("0", "-1"): return "M" + n
    if c in ("2", "3") and n not in ("0", "-1"): return "A" + n + ("(M)" if c == "2" else "")
    return None
dark = lambda r: r["light_conditions"] in ("4", "5", "6", "7")
ksi = lambda c: c["casualty_severity"] in ("1", "2")
def summarise(cs, cl, pop):
    k = [c for c in cs if ksi(c)]
    o = {"ksi": {y: sum(1 for c in k if c["collision_year"] == y) for y in YEARS},
         "killed": {y: sum(1 for c in cs if c["casualty_severity"] == "1" and c["collision_year"] == y) for y in YEARS},
         "all": {y: sum(1 for c in cs if c["collision_year"] == y) for y in YEARS}}
    o["ksi5"] = sum(o["ksi"].values()); o["killed5"] = sum(o["killed"].values())
    o["rate"] = round(o["ksi5"] / 5 / pop * 1e5, 1); o["rate2025"] = round(o["ksi"]["2025"] / pop * 1e5, 1); o["pop"] = pop
    o["users"] = dict(C.Counter(user(c["casualty_type"]) for c in k))
    o["users2025"] = dict(C.Counter(user(c["casualty_type"]) for c in k if c["collision_year"] == "2025"))
    kc = [r for r in cl if r["collision_severity"] in ("1", "2")]
    o["ksiCollisions"] = len(kc)
    o["darkShare"] = round(100 * sum(dark(r) for r in kc) / len(kc)) if kc else 0
    o["ruralShare"] = round(100 * sum(r["urban_or_rural_area"] == "2" for r in kc) / len(kc)) if kc else 0
    rc = C.Counter(road(r) for r in kc if road(r)); rd = C.Counter(road(CM[c["collision_index"]]) for c in cs if c["casualty_severity"] == "1" and road(CM[c["collision_index"]]))
    o["roads"] = [{"road": n, "ksiCollisions": v, "killed": rd.get(n, 0)} for n, v in sorted(rc.items(), key=lambda kv: (-kv[1], kv[0]))[:5]]
    o["minorShare"] = round(100 * sum(r["first_road_class"] in ("4", "5", "6") for r in kc) / len(kc)) if kc else 0
    return o
areas = {}
for code, name in ES.items():
    cl = [r for r in col if r["local_authority_ons_district"] == code]
    ids = {r["collision_index"] for r in cl}
    areas[name] = summarise([c for c in cas if c["collision_index"] in ids], cl, POP[code])
essex = summarise(cas, col, sum(POP.values()))
# month and darkness, county
kc = [r for r in col if r["collision_severity"] in ("1", "2")]
months = {}
for m in range(1, 13):
    x = [r for r in kc if int(r["date"].split("/")[1]) == m]
    months[m] = {"ksiCollisions": len(x), "dark": sum(dark(r) for r in x)}
essex["months"] = months
rank = sorted(areas, key=lambda n: -areas[n]["rate"])
for i, n in enumerate(rank): areas[n]["rank"] = i + 1
out = {"asOf": "2025", "asOfLabel": "the five years 2021 to 2025", "published": "2026-09-24",
       "source": "Department for Transport road casualty statistics (STATS19), 2021 to 2025, and ONS mid-2025 population estimates; analysis by The Seax",
       "notes": ["Counts are people killed or seriously injured in crashes reported to police, by the council area where the crash happened, not where people live.",
                 "Areas crossed by motorways and busy A roads carry a lot of through traffic, which pushes up their rate per resident."],
       "dfTpublishedKilled": {"2016": 63, "2017": 46, "2018": 48, "2019": 42, "2020": 47, "2021": 42, "2022": 47, "2023": 42, "2024": 45, "2025": 58},
       "dfTpublishedKSI_unadjusted": {"2016": 996, "2017": 903, "2018": 910, "2019": 824, "2020": 677, "2021": 794, "2022": 884, "2023": 867, "2024": 800, "2025": 965},
       "essex": essex, "areas": areas}
json.dump(out, open("data/roads/essex-2025.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(json.dumps({k: essex[k] for k in essex if k != "months"}, indent=0)[:3000])
for n in rank: a = areas[n]; print(f"{n:14} rate {a['rate']:5} r25 {a['rate2025']:5} ksi {a['ksi']} killed {a['killed']} dark {a['darkShare']} rural {a['ruralShare']} minor {a['minorShare']} roads {[(r['road'], r['ksiCollisions'], r['killed']) for r in a['roads']]}")
print(months)
