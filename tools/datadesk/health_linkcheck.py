"""Link check for the 1 Jan 2027 weekend health analysis: fetches each page linked in the story and records the HTTP
status and page title. Usage: python3 health_linkcheck.py OUTDIR"""
import json, os, re, sys, urllib.request
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
URLS = ["https://fingertips.phe.org.uk/", "https://fingertips.phe.org.uk/profile/tobacco-control",
        "https://fingertips.phe.org.uk/profile/physical-activity", "https://fingertips.phe.org.uk/profile/local-alcohol-profiles",
        "https://www.essexwellbeingservice.co.uk/services/stop-smoking",
        "https://essex.gov.uk/adult-social-care-and-health/health-and-wellbeing-services/stop-smoking",
        "https://www.thurrock.gov.uk/help-to-stop-smoking", "https://southend.everyonehealth.co.uk/services/stop-smoking-service/",
        "https://www.ons.gov.uk/peoplepopulationandcommunity/healthandsocialcare/healthandlifeexpectancies/datasets/smokinghabitsintheukanditsconstituentcountries"]
res = []
for u in URLS:
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (TheSeax linkcheck)"}), timeout=60) as r:
            h = r.read(300000).decode("utf-8", "replace"); st = r.status; fu = r.geturl()
        t = re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I)
        res.append({"url": u, "status": st, "final": fu, "title": " ".join(t.group(1).split())[:160] if t else ""})
    except Exception as e:
        res.append({"url": u, "error": str(e)[:200]})
    print(res[-1])
json.dump(res, open(os.path.join(OUT, "linkcheck.json"), "w"), indent=1)
