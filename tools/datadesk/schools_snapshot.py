"""One-off (owner, 4 Dec 2026): DfE 2025/26 provisional school results for every state secondary in Essex, Southend and
Thurrock, for the weekend schools analysis. Downloads the full England institution-level files from Explore Education
Statistics and keeps the Essex, Southend and Thurrock rows (plus England national rows) so they can be recounted."""
import csv, io, os, sys, urllib.request
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/schools"
os.makedirs(OUT, exist_ok=True)
SETS = {
    "ks4_performance": "bf138f04-daa2-4759-b950-937a17a4c675",
    "ks4_information": "561b00c2-5263-4517-abe9-2c6f8feb1f87",
    "ks5_performance": "4df51bd5-cd1c-422c-9e0e-58d772dc97e5",
    "ks5_information": "ed993bb3-6fb1-4508-bbd4-98db1431a874",
    "ks5_national": "1f3ae705-5f16-42b3-ac66-149fb28059ed",
    "ks4_la_by_type": "181e61e2-7dac-4cab-a2da-8fee9ea2a865",
    "ks4_district": "7821efa4-46a2-4de7-9392-8e3a412c75c6",
}
LAS = {"Essex", "Southend-on-Sea", "Thurrock"}
DISTRICTS = {"Basildon","Braintree","Brentwood","Castle Point","Chelmsford","Colchester","Epping Forest","Harlow","Maldon","Rochford","Tendring","Uttlesford","Southend-on-Sea","Thurrock"}
for name, sid in SETS.items():
    url = f"https://content.explore-education-statistics.service.gov.uk/api/data-set-files/{sid}/download"
    raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "TheSeax-datadesk"}), timeout=600).read()
    open(f"{OUT}/{name}_england.csv.size", "w").write(str(len(raw)))
    txt = raw.decode("utf-8-sig", "replace")
    rows = list(csv.reader(io.StringIO(txt)))
    head = rows[0]
    li = head.index("la_name") if "la_name" in head else None
    di = head.index("lad_name") if "lad_name" in head else None
    gl = head.index("geographic_level") if "geographic_level" in head else None
    keep = [head] + [r for r in rows[1:] if (li is not None and len(r) > li and r[li] in LAS) or (gl is not None and len(r) > gl and r[gl] in ("National", "Regional")) or (di is not None and len(r) > di and r[di] in DISTRICTS)]
    with open(f"{OUT}/{name}.csv", "w", newline="") as f:
        csv.writer(f).writerows(keep)
    print(name, len(rows) - 1, "rows in England file,", len(keep) - 1, "kept", flush=True)
