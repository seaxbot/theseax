"""Owner, Sun 13 Dec 2026 16:22: at 7pm make Kiran Kaur's police photo the main picture of the story
(it sits in the story body until then). Run from the repo root: python3 data/scheduled/2026-12-13-kaur/swap.py"""
import json, os, shutil, subprocess, sys

ID = "chafford-hundred-henry-nowak-killer-mother-kiran-kaur-legal-aid-deportation"
HERE = os.path.dirname(os.path.abspath(__file__))
GIT = ["git", "-c", "user.name=seaxbot", "-c", "user.email=seaxbot@users.noreply.github.com"]

subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
subprocess.run(["git", "reset", "-q", "--hard", "origin/main"], check=True)

p = json.load(open("data/portraits.json"))
if not any(ID in (x.get("ids") or []) for x in p):
    for suf in ("wide", "og"):
        shutil.copy(os.path.join(HERE, f"{ID}-{suf}.jpg"), f"img/people/{ID}-{suf}.jpg")
    p.append({"ids": [ID], "match": "(?!x)x", "name": "Kiran Kaur",
              "plainCaption": "Kiran Kaur. Picture: Hampshire Police",
              "wide": f"/img/people/{ID}-wide.jpg", "og": f"/img/people/{ID}-og.jpg",
              "creator": "Hampshire Police", "provider": "", "license": "", "licenseUrl": "", "source": "",
              "addedBy": "owner, 13 Dec 2026 16:23 (Kaur police photo; main picture from 19:00)"})
    json.dump(p, open("data/portraits.json", "w"), ensure_ascii=False, indent=1)
    subprocess.run(["git", "add", "data/portraits.json", f"img/people/{ID}-wide.jpg", f"img/people/{ID}-og.jpg"], check=True)
    subprocess.run(GIT + ["commit", "-qm", "Kaur photo becomes main picture (owner, 7pm)"], check=True)
    subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], check=True)

e = json.load(open("edition.json"))
s = next((x for x in e["stories"] if x["id"] == ID), None)
if not s:
    sys.exit("STOP: story not in edition")
s["charts"] = [c for c in (s.get("charts") or []) if "kiran-kaur" not in str(c.get("src", ""))]
s.pop("desk", None); s["section"] = "stories"
json.dump({"items": [s]}, open("/tmp/kaur-swap.json", "w"), ensure_ascii=False)
r = subprocess.run([sys.executable, "tools/publish.py", "--items", "/tmp/kaur-swap.json", "--desk", "owner"])
print("SWAPPED" if r.returncode == 0 else "STOP: publish failed")
