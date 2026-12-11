"""Recount for The Seax's empty homes weekend analysis (11 Dec 2026). Computes every figure in the story straight from
the raw MHCLG files saved by .github/workflows/emptyhomes-snapshot.yml on the branch "emptyhomes-snapshot" (Council
Taxbase 2023 to 2026, local authority level data, converted sheet by sheet to CSV; Live Table 615; manifest.json holds
the SHA256 checksums of the official files). Copied into data/sources/emptyhomes-2026-12/.
Run from the repo root: python3 tools/datadesk/emptyhomes_recount_2026_12.py [SRC]
Writes data/emptyhomes/essex-2026.json (look-up and charts) and prints every figure used in the copy."""
import csv, json, os, re, sys

SRC = sys.argv[1] if len(sys.argv) > 1 else "data/sources/emptyhomes-2026-12/"
ESSEX = {"E07000066": "Basildon", "E07000067": "Braintree", "E07000068": "Brentwood", "E07000069": "Castle Point",
         "E07000070": "Chelmsford", "E07000071": "Colchester", "E07000072": "Epping Forest", "E07000073": "Harlow",
         "E07000074": "Maldon", "E07000075": "Rochford", "E07000076": "Tendring", "E07000077": "Uttlesford",
         "E06000033": "Southend-on-Sea", "E06000034": "Thurrock"}
ENG = "E92000001"


def rows(f):
    return list(csv.reader(open(os.path.join(SRC, f), encoding="utf-8")))


def num(x):
    x = str(x).strip().replace(",", "")
    return float(x) if re.match(r"^-?[\d.]+$", x) else None


def tables(f, title_row=4, head_row=5):
    """Wide MHCLG sheet -> {table number: {ons code: total}}; the total is the 'Total' column of each table."""
    R = rows(f)
    titles = [(j, c) for j, c in enumerate(R[title_row]) if c.strip()]
    H = R[head_row]
    out, labels = {}, {}
    for k, (j, t) in enumerate(titles):
        end = titles[k + 1][0] if k + 1 < len(titles) else len(H)
        m = re.match(r"Table\s+([\d.]+?)\.?\s", t)
        key = m.group(1) if m else t
        tot = [c for c in range(j, end) if H[c].strip().lower() == "total"]
        col = tot[0] if tot else j
        labels[key] = t
        out[key] = {r[1]: r[col] for r in R[head_row + 1:] if len(r) > col and re.match(r"E\d{8}$", r[1] or "")}
    return out, labels


def ctb(year):
    pre = {2026: "ctb2026_2026_Local_Authority_Drop_Down__", 2025: "ctb2025_2025_Local_Authority_Drop_Down__",
           2024: "ctb2024_Council_Taxbase_Local_Authority_Level_Data_2024__",
           2023: "ctb2023_Council_Taxbase_Local_Authority_Level_Data_2023__revised___"}[year]
    T, L = tables(pre + "Council_Taxbase_Data.csv")
    return T, L, pre


def find(L, line):
    """table key whose title ends '(Line N)'"""
    k = [k for k, t in L.items() if re.search(r"\(Line %s\)\s*$" % re.escape(line), t.strip())]
    assert len(k) == 1, (line, k)
    return k[0]


Y = {}
for yr in (2026, 2025, 2024, 2023):
    T, L, pre = ctb(yr)
    g = lambda line: {c: num(v) for c, v in T[find(L, line)].items()}
    Y[yr] = {"dwellings": g("1"), "empty": g("15"), "lt6": g("16"), "lt18": g("18"), "premium": g("14"),
             "second": g("11"), "pre": pre, "labels": {l: L[find(L, l)] for l in ("1", "15", "16", "18", "14", "11")}}

# Live Table 615 long-term vacants (every year since 2004)
R = rows("lt615_Live_Table_615__All_long_term_vacants.csv")
hdr = R[2]
dates = hdr[2:]
LT = {r[0]: [num(x) for x in r[2:]] for r in R[3:] if r and re.match(r"E\d{8}$", r[0] or "")}

# Empty Properties Data 2026: premium by how long empty
E26, EL = tables("ctb2026_2026_Local_Authority_Drop_Down__Empty_Properties_Data.csv")
dur = {"1-2": "5.16", "2-5": "5.23", "5-10": "5.30", "10+": "5.38"}
nopr = {"1-2": "5.12", "2-5": "5.17", "5-10": "5.24", "10+": "5.31"}
APPLIED = {c: v for c, v in tables("ctb2026_2026_Local_Authority_Drop_Down__Empty_Properties_Data.csv")[0]["5.09"].items()}
# 5.09 is a text answer; tables() took its first column. Read it raw:
R5 = rows("ctb2026_2026_Local_Authority_Drop_Down__Empty_Properties_Data.csv")
c509 = [j for j, c in enumerate(R5[4]) if c.startswith("Table 5.09")][0]
APPLIED = {r[1]: r[c509] for r in R5[6:] if len(r) > c509 and re.match(r"E\d{8}$", r[1] or "")}

# Homelessness context (already published, from data/homelessness/essex-2026-06.json)
TA = json.load(open("data/homelessness/essex-2026-06.json"))

areas = {}
for code, name in ESSEX.items():
    d26, d25 = Y[2026], Y[2025]
    a = {"code": code,
         "dwellings": int(d26["dwellings"][code]), "empty": int(d26["empty"][code]), "lt": int(d26["lt18"][code]),
         "lt16": int(d26["lt6"][code]), "premium": int(d26["premium"][code]), "second": int(d26["second"][code]),
         "second2024": int(Y[2024]["second"][code]),
         "lt2025": int(d25["lt18"][code]), "lt2024": int(Y[2024]["lt18"][code]), "lt2023": int(Y[2023]["lt18"][code]),
         "dwellings2025": int(d25["dwellings"][code]), "empty2025": int(d25["empty"][code]),
         "premium2025": int(d25["premium"][code]), "second2025": int(d25["second"][code]),
         "dur": {k: int(num(E26[v][code]) or 0) for k, v in dur.items()},
         "durNoPremium": {k: int(num(E26[v][code]) or 0) for k, v in nopr.items()},
         "applied": APPLIED.get(code, ""),
         "lt615": {dates[i]: LT[code][i] for i in range(len(dates)) if code in LT}}
    a["per1000"] = round(a["lt"] / a["dwellings"] * 1000, 1)
    a["per1000_2025"] = round(a["lt2025"] / a["dwellings2025"] * 1000, 1)
    a["oneIn"] = round(a["dwellings"] / a["lt"])
    a["change"] = a["lt"] - a["lt2025"]
    a["changePct"] = round((a["lt"] - a["lt2025"]) / a["lt2025"] * 100, 1)
    a["over1"] = sum(a["dur"].values())
    areas[name] = a

def tot(key):
    return sum(areas[n][key] for n in areas)
ess = {k: tot(k) for k in ("dwellings", "empty", "lt", "lt16", "second2024", "premium", "second", "lt2025", "lt2024", "lt2023",
                           "dwellings2025", "empty2025", "premium2025", "second2025", "over1")}
ess["dur"] = {k: sum(areas[n]["dur"][k] for n in areas) for k in dur}
ess["per1000"] = round(ess["lt"] / ess["dwellings"] * 1000, 1)
ess["per1000_2025"] = round(ess["lt2025"] / ess["dwellings2025"] * 1000, 1)
ess["changePct"] = round((ess["lt"] - ess["lt2025"]) / ess["lt2025"] * 100, 1)
ess["oneIn"] = round(ess["dwellings"] / ess["lt"])
eng = {"dwellings": Y[2026]["dwellings"][ENG], "lt": Y[2026]["lt18"][ENG], "lt2025": Y[2025]["lt18"][ENG], "second2025": Y[2025]["second"][ENG], "second2024": Y[2024]["second"][ENG],
       "dwellings2025": Y[2025]["dwellings"][ENG], "empty": Y[2026]["empty"][ENG], "premium": Y[2026]["premium"][ENG],
       "second": Y[2026]["second"][ENG]}
eng["per1000"] = round(eng["lt"] / eng["dwellings"] * 1000, 1)
eng["per1000_2025"] = round(eng["lt2025"] / eng["dwellings2025"] * 1000, 1)
eng["changePct"] = round((eng["lt"] - eng["lt2025"]) / eng["lt2025"] * 100, 1)

# Essex trend: LT615 (2004 to 2025; its long-term vacants are Council Taxbase line 18) and the 2026 line 18
trend = {}
for i, dt in enumerate(dates):
    vals = [LT[c][i] for c in ESSEX if c in LT]
    if all(v is not None for v in vals):
        trend[dt[-4:]] = round(sum(vals))
trend["2026"] = ess["lt"]
engtrend = {dt[-4:]: round(LT[ENG][i]) for i, dt in enumerate(dates)}
engtrend["2026"] = int(eng["lt"])

rank = sorted(areas, key=lambda n: -areas[n]["per1000"])
for i, n in enumerate(rank):
    areas[n]["rank"] = i + 1
for n in areas:
    t = TA["areas"].get(n) or {}
    areas[n]["taHouseholds"] = t.get("hh26")

if __name__ == "__main__":
    print("LABELS 2026:", json.dumps(Y[2026]["labels"], indent=1))
    print("LABELS 2025:", json.dumps(Y[2025]["labels"], indent=1))
    print("%-16s %7s %6s %6s %6s %6s %6s %7s %5s %6s %6s | %s" % ("area", "dwell", "empty", "lt", "lt25", "chg%", "p1000", "p1000_25", "prem", "2nd", "10y+", "lt615 2025 / lt16"))
    for n in rank:
        a = areas[n]
        print("%-16s %7d %6d %6d %6d %6.1f %6.1f %7.1f %5d %6d %6d | %s %s  dur %s nopr %s applied %s TA %s" % (
            n, a["dwellings"], a["empty"], a["lt"], a["lt2025"], a["changePct"], a["per1000"], a["per1000_2025"],
            a["premium"], a["second"], a["dur"]["10+"], a["lt615"].get("06/10/2025"), a["lt16"], a["dur"], a["durNoPremium"],
            a["applied"][:30], a["taHouseholds"]))
    print("ESSEX", json.dumps(ess))
    print("ENGLAND", json.dumps(eng))
    print("TREND", json.dumps(trend))
    print("ENG TREND", json.dumps(engtrend))

    # ---- data file for the look-up and charts
    LABEL = {"Southend-on-Sea": "Southend"}
    out = {"asOf": "2026-10-05", "asOfLabel": "on 5 October 2026",
           "source": "The Seax analysis of MHCLG Council Taxbase 2026 and Live Table 615, Open Government Licence",
           "notes": ["Long-term empty homes are homes that have stood empty and substantially unfurnished for more than six months, as recorded for council tax (the government's own long-term vacant measure).",
                     "Counts can change when a council reviews its records, so a big rise or fall may partly reflect checks rather than homes coming empty or back into use.",
                     "Homes charged the empty homes premium have been empty for more than a year; Braintree, Castle Point, Harlow and Thurrock could not split homes empty for one to two years from those empty for two to five."],
           "essex": {k: ess[k] for k in ("dwellings", "empty", "lt", "lt2025", "premium", "premium2025", "second", "second2025", "second2024", "per1000", "per1000_2025", "changePct", "oneIn", "dur")},
           "england": {k: (round(v, 1) if isinstance(v, float) and k.startswith("per") or k == "changePct" else int(v)) for k, v in eng.items()},
           "trend": trend, "englandTrend": engtrend, "areas": {}}
    out["essex"]["trend"] = trend
    for n in sorted(areas):
        a = areas[n]
        t = {k[-4:]: int(v) for k, v in a["lt615"].items() if v is not None and int(k[-4:]) >= 2016}
        t["2026"] = a["lt"]
        out["areas"][LABEL.get(n, n)] = {"council": n, "dwellings": a["dwellings"], "empty": a["empty"], "lt": a["lt"],
            "lt2025": a["lt2025"], "change": a["change"], "changePct": a["changePct"], "per1000": a["per1000"],
            "oneIn": a["oneIn"], "rank": a["rank"], "premium": a["premium"], "premium2025": a["premium2025"],
            "dur": a["dur"], "second": a["second"], "second2024": a["second2024"], "trend": t,
            "premiumFrom": (2 if "2 years" in a["applied"] else 1 if "1 year" in a["applied"] else None),
            "splitOneTwo": not (a["dur"]["1-2"] == 0 and n in ("Braintree", "Castle Point", "Harlow", "Thurrock"))}
    os.makedirs("data/emptyhomes", exist_ok=True)
    json.dump(out, open("data/emptyhomes/essex-2026.json", "w"), ensure_ascii=False, indent=1)
    up = [n for n in areas if areas[n]["change"] > 0]; down = [n for n in areas if areas[n]["change"] < 0]
    print("UP", len(up), up); print("DOWN", len(down), down)
    print("since 2015 x", round(ess["lt"] / trend["2015"], 2), "previous peak", max((v, k) for k, v in trend.items() if k < "2025"))
    print("premium change %", round((ess["premium"] - ess["premium2025"]) / ess["premium2025"] * 100, 1),
          "second 2024->2026 %", round((ess["second"] - ess["second2024"]) / ess["second2024"] * 100, 1),
          "second 2025->2026 %", round((ess["second"] - ess["second2025"]) / ess["second2025"] * 100, 1),
          "eng second 2024->2026 %", round((eng["second"] - eng["second2024"]) / eng["second2024"] * 100, 1),
          "eng lt record?", eng["lt"] > max(v for k, v in engtrend.items() if k < "2026"))
    print("TA households 12 areas", TA["essex12"]["hh26"], "children", TA["essex12"]["ch26"])
    print("10+ by area", sorted(((areas[n]["dur"]["10+"], n) for n in areas), reverse=True)[:4])
    print("empty all 2025->2026 %", round((ess["empty"] - ess["empty2025"]) / ess["empty2025"] * 100, 1))
