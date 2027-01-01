"""Second pass for the 1 Jan 2027 weekend health analysis: the ONS 2025 edition of "Smoking habits in the UK and its
constituent countries" (independent check on the smoking figures), the ONS Explore Local Statistics all-datasets
file and adult obesity CSV (independent check on the Active Lives figures), and Sport England's 2024-25 report.
Usage: python3 health_snapshot2.py OUTDIR"""
import json, os, sys, time, hashlib, urllib.request
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
RAW = os.path.join(OUT, "raw2"); os.makedirs(RAW, exist_ok=True)
H = {"User-Agent": "TheSeax-datadesk/1.0 (theseax.com)"}
URLS = {
 "ons_smoking_2025.xlsx": "https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/healthandsocialcare/healthandlifeexpectancies/datasets/smokinghabitsintheukanditsconstituentcountries/2025/smokinghabitsintheukanditsconstituentcountries202609221121.xlsx",
 "ons_smoking_2024.xlsx": "https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/healthandsocialcare/healthandlifeexpectancies/datasets/smokinghabitsintheukanditsconstituentcountries/2024/smokinghabitsintheukanditsconstituentcountries2024v3.xlsx",
 "ons_els_all_datasets.xlsx": "https://www.ons.gov.uk/explore-local-statistics/files/all-datasets.xlsx",
 "ons_els_obesity_all.csv": "https://www.ons.gov.uk/explore-local-statistics/api/v1/data/adult-obesity-prevalence.csv?time=all",
 "sport_england_2024_25_report.pdf": "https://sportengland-production-files.s3.eu-west-2.amazonaws.com/s3fs-public/2026-04/Active%20Lives%20Adult%20Survey%20November%202024-25%20Report_.pdf?VersionId=eNbVPPXI6E4LS5ozt489Yr_FnGdH84zQ",
 "ons_smoking_bulletin_2025.html": "https://www.ons.gov.uk/peoplepopulationandcommunity/healthandsocialcare/healthandlifeexpectancies/bulletins/adultsmokinghabitsingreatbritain/2025",
}
man = []
for fn, u in URLS.items():
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=240) as r:
                b = r.read()
            open(os.path.join(RAW, fn), "wb").write(b)
            man.append({"file": "raw2/" + fn, "url": u, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()})
            print("saved", fn, len(b)); break
        except Exception as e:
            print("retry", i, fn, e); time.sleep(5)
json.dump(man, open(os.path.join(OUT, "manifest2.json"), "w"), indent=1)
