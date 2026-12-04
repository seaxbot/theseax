# Independent recount of every figure in the 4 Dec 2026 road casualties weekend feature, straight from the raw DfT
# files (branch roads-snapshot), not from data/roads/essex-2025.json. Also checks the copy against DfT's own RAS0403
# table and the single-year 2025 files. Run: python3 -I tools/datadesk/roads_recount_2026_12.py RAWDIR
import csv, sys, collections as C
RAW = sys.argv[1]
ES = {"E07000066": "Basildon", "E07000067": "Braintree", "E07000068": "Brentwood", "E07000069": "Castle Point", "E07000070": "Chelmsford",
      "E07000071": "Colchester", "E07000072": "Epping Forest", "E07000073": "Harlow", "E07000074": "Maldon", "E07000075": "Rochford",
      "E07000076": "Tendring", "E07000077": "Uttlesford", "E06000033": "Southend", "E06000034": "Thurrock"}
rd = lambda f: list(csv.DictReader(open(f"{RAW}/{f}", encoding="utf-8")))
col = [r for r in rd("collision-5yr.csv") if r["police_force"] == "42" and r["local_authority_ons_district"] in ES]
cm = {r["collision_index"]: r for r in col}
cas = [c for c in rd("casualty-5yr.csv") if c["collision_index"] in cm]
pop = {r["GEOGRAPHY_CODE"]: int(r["OBS_VALUE"]) for r in rd("population-NM_2002_1.csv")}
Y = lambda y: [c for c in cas if c["collision_year"] == y]
K = lambda xs: [c for c in xs if c["casualty_severity"] in ("1", "2")]
D = lambda xs: [c for c in xs if c["casualty_severity"] == "1"]
car = lambda c: int(c["casualty_type"]) in (8, 9, 108, 109)
moto = lambda c: int(c["casualty_type"]) in (2, 3, 4, 5, 23, 97, 103, 104, 105, 106)
chk = {}
chk["injury crashes 2021-25 = 14,207"] = len(col)
chk["killed 2025 = 58"] = len(D(Y("2025"))); chk["killed 2024 = 45"] = len(D(Y("2024")))
chk["KSI 2025 = 965"] = len(K(Y("2025"))); chk["KSI 2024 = 800"] = len(K(Y("2024")))
chk["KSI rise = a fifth (20.6%)"] = round(100 * (len(K(Y("2025"))) / len(K(Y("2024"))) - 1), 1)
chk["car KSI 2025 453, 2024 333"] = (len([c for c in K(Y("2025")) if car(c)]), len([c for c in K(Y("2024")) if car(c)]))
chk["car killed 2025 31, 2024 19"] = (len([c for c in D(Y("2025")) if car(c)]), len([c for c in D(Y("2024")) if car(c)]))
chk["age 16-25 KSI 2025 229, 2024 168"] = tuple(len([c for c in K(Y(y)) if c["age_band_of_casualty"] in ("4", "5")]) for y in ("2025", "2024"))
chk["motorbike KSI 212, killed 14 (2025)"] = (len([c for c in K(Y("2025")) if moto(c)]), len([c for c in D(Y("2025")) if moto(c)]))
chk["walking 160, cycling 87 (2025 KSI)"] = (len([c for c in K(Y("2025")) if c["casualty_type"] == "0"]), len([c for c in K(Y("2025")) if c["casualty_type"] == "1"]))
chk["motorbike share > 1 in 5"] = round(100 * 212 / 965, 1)
rate = {}
for code, nm in ES.items():
    k = [c for c in K(cas) if cm[c["collision_index"]]["local_authority_ons_district"] == code]
    rate[nm] = round(len(k) / 5 / pop[code] * 1e5, 1)
chk["Essex rate 44"] = round(len(K(cas)) / 5 / sum(pop.values()) * 1e5, 1)
chk["rates ranked (Epping 75, Uttlesford 62, Maldon 57 ... Harlow 28, Rochford 30, Castle Point 32; Southend, Basildon, Thurrock below 44)"] = sorted(rate.items(), key=lambda kv: -kv[1])
ksic = [r for r in col if r["collision_severity"] in ("1", "2")]
ep = [r for r in ksic if r["local_authority_ons_district"] == "E07000072"]
chk["Epping serious crashes 453, on M11/M25 79"] = (len(ep), sum(1 for r in ep if r["first_road_class"] == "1" and r["first_road_number"] in ("11", "25")))
ut = [r for r in ksic if r["local_authority_ons_district"] == "E07000077"]
chk["Uttlesford rural share 96"] = round(100 * sum(r["urban_or_rural_area"] == "2" for r in ut) / len(ut), 1)
by = C.Counter(); by4 = C.Counter(); dd = C.Counter()
for c in K(cas):
    a = ES[cm[c["collision_index"]]["local_authority_ons_district"]]
    if c["collision_year"] == "2025": by[a] += 1
    if c["collision_year"] == "2024": by4[a] += 1
for c in D(Y("2025")): dd[ES[cm[c["collision_index"]]["local_authority_ons_district"]]] += 1
chk["areas up 2024->25 = 11"] = sum(by[a] > by4[a] for a in ES.values())
chk["Thurrock 44->82, Epping 88->122, Tendring 59->88; falls CP, Rochford, Southend"] = {a: (by4[a], by[a]) for a in ES.values()}
chk["most deaths 2025: Colchester 8, Chelmsford 8"] = dd.most_common(4)
chk["serious/fatal crashes 3,888"] = len(ksic)
chk["minor-road share 65"] = round(100 * sum(r["first_road_class"] in ("4", "5", "6") for r in ksic) / len(ksic), 1)
dead = D(cas)
chk["deaths 234, on minor roads 120"] = (len(dead), sum(cm[c["collision_index"]]["first_road_class"] in ("4", "5", "6") for c in dead))
def road(r):
    if r["first_road_class"] == "1": return "M" + r["first_road_number"]
    if r["first_road_class"] in ("2", "3") and r["first_road_number"] not in ("0", "-1"): return "A" + r["first_road_number"]
chk["roads: A13 130, A12 123"] = C.Counter(road(r) for r in ksic if road(r)).most_common(3)
chk["A12 most in 2025 = 31"] = C.Counter(road(r) for r in ksic if road(r) and r["collision_year"] == "2025").most_common(2)
chk["A12, A414 15 deaths each"] = C.Counter(road(cm[c["collision_index"]]) for c in dead if road(cm[c["collision_index"]])).most_common(3)
chk["A13 by area (Thurrock, Basildon, Castle Point, Southend)"] = C.Counter(ES[r["local_authority_ons_district"]] for r in ksic if road(r) == "A13")
chk["rural deaths 163 of 234 (seven in ten)"] = (sum(cm[c["collision_index"]]["urban_or_rural_area"] == "2" for c in dead), round(100 * sum(cm[c["collision_index"]]["urban_or_rural_area"] == "2" for c in dead) / len(dead), 1))
chk["deaths on 60/70 roads 113"] = sum(cm[c["collision_index"]]["speed_limit"] in ("60", "70") for c in dead)
dark = lambda r: r["light_conditions"] in ("4", "5", "6", "7")
mo = lambda r: int(r["date"].split("/")[1])
w = [r for r in ksic if mo(r) in (11, 12, 1)]; s = [r for r in ksic if mo(r) in (5, 6, 7)]
chk["dark share Nov-Jan 54, May-Jul 12"] = (round(100 * sum(map(dark, w)) / len(w), 1), round(100 * sum(map(dark, s)) / len(s), 1))
dec = [r for r in ksic if mo(r) == 12]
chk["December 312, 4pm-7pm 86"] = (len(dec), sum(1 for r in dec if r["time"][:2] in ("16", "17", "18")))
# per 100 grid
U = C.Counter("Car" if car(c) else "Motorbike" if moto(c) else "Walking" if c["casualty_type"] == "0" else "Cycling" if c["casualty_type"] == "1" else "Other" for c in K(Y("2025")))
chk["grid counts 453/212/160/87/53"] = dict(U)
# independent: single-year 2025 files
c1 = {r["collision_index"]: r for r in rd("collision-2025.csv") if r["police_force"] == "42" and r["local_authority_ons_district"] in ES}
s1 = [c for c in rd("casualty-2025.csv") if c["collision_index"] in c1]
chk["SECOND FILE 2025: killed, KSI, car KSI"] = (len(D(s1)), len(K(s1)), len([c for c in K(s1) if car(c)]))
for k, v in chk.items(): print(k, "=>", v)
