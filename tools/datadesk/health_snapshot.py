"""One-off snapshot for The Seax's weekend health analysis (weekend desk, 1 Jan 2027): adult smoking, physical
activity and weight by council area, as the smoke-free generation law starts. Downloads OHID Fingertips data (all
areas, all periods) for a list of indicators, their metadata, the ONS "Smoking habits in the UK and its constituent
countries" dataset and the ONS bulletin page. Keeps every raw file. Open Government Licence data.
Usage: python3 health_snapshot.py OUTDIR"""
import json, os, re, sys, time, hashlib, urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
RAW = os.path.join(OUT, "raw"); PAGES = os.path.join(OUT, "pages")
for d in (RAW, PAGES):
    os.makedirs(d, exist_ok=True)
H = {"User-Agent": "TheSeax-datadesk/1.0 (theseax.com)"}
FT = "https://fingertips.phe.org.uk/api"
IND = [92443, 92445, 93748, 93014, 93015, 93088, 93764, 93763, 91380, 90366, 92901, 93505, 93506, 93085]

def get(url, binary=False, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=240) as r:
                b = r.read()
                return b if binary else b.decode("utf-8", "replace")
        except Exception as e:
            print("retry", i, url, e); time.sleep(5 * (i + 1))
    print("FAILED", url); return None

man = {"_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "files": []}
def save(name, b, url):
    if b is None:
        return
    if isinstance(b, str):
        b = b.encode("utf-8")
    open(os.path.join(RAW, name), "wb").write(b)
    man["files"].append({"file": "raw/" + name, "url": url, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()})
    print("saved", name, len(b))

# area types
save("ft_area_types.json", get(FT + "/area_types"), FT + "/area_types")
for ind in IND:
    u = f"{FT}/indicator_metadata/csv/by_indicator_id?indicator_ids={ind}"
    save(f"ft_meta_{ind}.csv", get(u), u)
    got = False
    for at in (501, 401, 502):
        u = f"{FT}/all_data/csv/by_indicator_id?indicator_ids={ind}&child_area_type_id={at}&parent_area_type_id=15"
        b = get(u, binary=True, tries=2)
        if b and len(b) > 500:
            save(f"ft_data_{ind}_at{at}.csv", b, u); got = True
    if not got:
        u = f"{FT}/all_data/csv/by_indicator_id?indicator_ids={ind}"
        save(f"ft_data_{ind}_default.csv", get(u, binary=True, tries=2), u)
    time.sleep(1)

# ONS smoking dataset and bulletin
ONS = "https://www.ons.gov.uk"
for key, path in {
    "ons_smoking_dataset": "/peoplepopulationandcommunity/healthandsocialcare/healthandlifeexpectancies/datasets/smokinghabitsintheukanditsconstituentcountries",
    "ons_smoking_bulletin": "/peoplepopulationandcommunity/healthandsocialcare/healthandlifeexpectancies/bulletins/adultsmokinghabitsingreatbritain/latest",
    "ons_ecig_dataset": "/peoplepopulationandcommunity/healthandsocialcare/drugusealcoholandsmoking/datasets/ecigaretteuseingreatbritain",
}.items():
    h = get(ONS + path)
    if not h:
        continue
    open(os.path.join(PAGES, key + ".html"), "w").write(h)
    man["files"].append({"file": "pages/" + key + ".html", "url": ONS + path})
    if "dataset" in key:
        links = sorted(set(re.findall(r'href="(/file\?uri=[^"]+\.(?:xlsx|xls|csv|ods))"', h)))
        print(key, "links", links[:10])
        for l in links[:3]:
            u = ONS + l.replace("&amp;", "&")
            save(key + "_" + l.rsplit("/", 1)[-1], get(u, binary=True), u)

json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
print("done", len(man["files"]))
