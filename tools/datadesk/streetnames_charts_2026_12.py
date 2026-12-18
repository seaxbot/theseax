# Charts for the 18 Dec 2026 weekend feature on Essex street names: a grid of 100 squares (Britain's "Chase" roads), a
# shaded Essex map (Chase roads per 1,000 streets), a ranked bar of the commonest names beside their rank in Britain, and
# a point map of twelve festive street names. Run from the repo root after tools/datadesk/streetnames_recount_2026_12.py.
# Usage: python3 tools/datadesk/streetnames_charts_2026_12.py SNAPDIR
import gzip, csv, json, re, sys, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Patch, Rectangle
from matplotlib.path import Path
from matplotlib import font_manager as fm
for f in fm.findSystemFonts():
    if "Inter" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Inter"
D = json.load(open("data/streetnames/essex-2026-12.json")); A = D["areas"]; F = D["facts"]
BG = "#fbfbf9"; INK = "#1a1a1a"; MUTE = "#666"
SEQ = ["#f3e6ee", "#dcb9cd", "#bd7fa2", "#934373", "#5f1c47"]
GREY = "#d9d7d0"; GREEN = "#1e6b45"; RED = "#b3202c"
SRC = "Source: The Seax analysis of OS Open Names, October 2026. Contains OS data © Crown copyright and database right 2026, Open Government Licence"
OUT = "img/charts/"
def frame(title, sub, size=(16, 10.6)):
    fig = plt.figure(figsize=size, dpi=100); fig.patch.set_facecolor(BG)
    fig.text(0.035, 0.925, title, fontsize=30, fontweight="bold", color="#111")
    fig.text(0.035, 0.883, sub, fontsize=17, color="#555")
    fig.text(0.035, 0.025, SRC, fontsize=11.5, color="#888")
    return fig

# ---- 1. Grid: out of every 100 Chase roads in Britain
share = round(F["chaseEssex"] / F["chaseGB"] * 100); wy = round(F["chaseByCounty"]["West Yorkshire"] / F["chaseGB"] * 100)
assert (share, wy) == (27, 10)
fig = frame("Of every 100 'Chase' roads in Britain, 27 are in Essex", "Each square is one in every hundred roads in Great Britain with a name ending in 'Chase', rounded to add up to 100")
ax = fig.add_axes([0.05, 0.09, 0.50, 0.755]); ax.set_facecolor(BG)
for i in range(100):
    col, row = i // 10, i % 10
    ax.add_patch(Rectangle((col, 9 - row), 0.88, 0.88, color=SEQ[4] if i < share else SEQ[1] if i < share + wy else GREY, lw=0))
ax.set_xlim(-0.1, 10); ax.set_ylim(-0.1, 10); ax.set_aspect("equal"); ax.axis("off")
for y, c, big, t in ((0.66, SEQ[4], "27", "in Essex, including Southend\nand Thurrock (297 roads)"), (0.45, SEQ[1], "10", "in West Yorkshire, the next\nhighest county (109 roads)"),
                     (0.24, GREY, "63", "everywhere else in England,\nScotland and Wales (710 roads)")):
    fig.add_artist(Rectangle((0.585, y - 0.005), 0.022, 0.075, color=c, transform=fig.transFigure))
    fig.text(0.625, y + 0.033, big, fontsize=46, fontweight="bold", color="#111", va="center")
    fig.text(0.70, y + 0.033, t, fontsize=17, color=INK, va="center", linespacing=1.35)
assert F["chaseGB"] - F["chaseEssex"] - F["chaseByCounty"]["West Yorkshire"] == 710
fig.savefig(OUT + "essex-street-names-chase-grid-2026.png", facecolor=BG); plt.close(fig)

# ---- map helpers (ESSEX_MAP outlines in index.html)
src = open("index.html", encoding="utf-8").read()
M = json.loads(re.search(r"^const ESSEX_MAP = (.*?);\s*$", src, re.M).group(1))
NM = {"Southend-on-Sea": "Southend"}
def path_of(d):
    verts, codes = [], []
    for cmd, xs, ys in re.findall(r"([MLZ])\s*(-?[\d.]+)?\s*(-?[\d.]+)?", d):
        if cmd == "Z": verts.append(verts[-1] if verts else (0, 0)); codes.append(Path.CLOSEPOLY)
        else: verts.append((float(xs), float(ys))); codes.append(Path.MOVETO if cmd == "M" else Path.LINETO)
    return Path(verts, codes)
xs = []; ys = []
for dn, d in M["districts"].items():
    for x, y in re.findall(r"(-?[\d.]+)\s+(-?[\d.]+)", d): xs.append(float(x)); ys.append(float(y))
def mapax(fig, box, pad=10):
    ax = fig.add_axes(box); ax.set_facecolor(BG)
    ax.set_xlim(min(xs) - pad, max(xs) + pad); ax.set_ylim(max(ys) + pad, min(ys) - pad); ax.set_aspect("equal"); ax.axis("off"); return ax
cent = M.get("centroids", {})

# ---- 2. Map: Chase roads for every 1,000 streets
bins = [(0, 5, "Under 5"), (5, 10, "5 to 9.9"), (10, 15, "10 to 14.9"), (15, 20, "15 to 19.9"), (20, 999, "20 or more")]
def colour(p): return next(SEQ[i] for i, (lo, hi, _) in enumerate(bins) if lo <= p < hi)
fig = frame("Maldon is the home of the chase", "Roads with a name ending in 'Chase' for every 1,000 streets, by council area, with the number of roads in brackets", size=(16, 13))
ax = mapax(fig, [0.03, 0.15, 0.94, 0.70])
for dn, d in M["districts"].items():
    ax.add_patch(PathPatch(path_of(d), facecolor=colour(A[NM.get(dn, dn)]["per1000"]), edgecolor=BG, lw=2.2))
OFF = {"Castle Point": (0, 0), "Southend-on-Sea": (14, 12), "Rochford": (-38, -10), "Harlow": (0, -6), "Brentwood": (0, 0), "Maldon": (-25, 52)}
for dn in M["districts"]:
    nm = NM.get(dn, dn); p = A[nm]["per1000"]; lab = f"{p:.1f} ({A[nm]['chase']})"; c = cent.get(dn)
    cx, cy = (c[0], c[1]) if isinstance(c, list) else (c["x"], c["y"])
    dx, dy = OFF.get(dn, (0, 0)); dark = colour(p) in SEQ[3:]
    if dn == "Castle Point":
        ax.annotate(f"Castle Point\n{lab}", xy=(cx, cy), xytext=(cx + 70, cy + 58), ha="center", va="center", fontsize=12.5, fontweight="bold", color=INK,
                    arrowprops=dict(arrowstyle="-", color="#555", lw=1.2), linespacing=1.15); continue
    ax.text(cx + dx, cy + dy, f"{nm}\n{lab}", ha="center", va="center", fontsize=13 if nm not in ("Harlow", "Southend") else 11,
            fontweight="bold", color="#fff" if dark else INK, linespacing=1.15)
fig.legend(handles=[Patch(color=SEQ[i], label=b[2]) for i, b in enumerate(bins)], loc="lower left", bbox_to_anchor=(0.05, 0.06), ncol=5, frameon=False, fontsize=14,
           title=f"Chase roads per 1,000 streets (Essex {F['chasePer1000Essex']}, rest of Great Britain {F['chasePer1000RestGB']:.1f})", title_fontsize=14)
fig.savefig(OUT + "essex-street-names-chase-map-2026.png", facecolor=BG); plt.close(fig)

# ---- 3. Ranked bars: commonest names in Essex, with rank in Britain
T = F["top"][:10]
o = lambda n: f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
assert T[9]["essex"] == 27 and F["top"][11]["essex"] == 27      # Manor Road, New Road and Rectory Road tie for tenth
T = F["top"][:9]
fig = frame("Church Road tops the list in Essex, not High Street", "The nine most common street names in Essex, and where each ranks across Great Britain", size=(16, 10.6))
ax = fig.add_axes([0.17, 0.09, 0.62, 0.71]); ax.set_facecolor(BG)
for i, t in enumerate(T):
    y = len(T) - 1 - i; hi = t["name"] in ("The Chase",)
    ax.barh(y, t["essex"], color=SEQ[4] if hi else SEQ[2], height=0.66)
    ax.text(t["essex"] + 1, y, f"{t['essex']}", va="center", fontsize=18, fontweight="bold", color=INK)
    ax.text(88, y, o(t["gbRank"]), va="center", ha="center", fontsize=18, fontweight="bold" if hi else "normal", color=SEQ[4] if hi else INK)
ax.text(88, len(T) - 0.35, "Rank in Britain", ha="center", fontsize=14, color=MUTE); ax.text(0, len(T) - 0.35, "Number of streets in Essex", ha="left", fontsize=14, color=MUTE)
ax.set_yticks(range(len(T))); ax.set_yticklabels([t["name"] for t in T][::-1], fontsize=17, color=INK)
ax.set_xlim(0, 80); ax.set_ylim(-0.6, len(T) - 0.4); ax.set_xticks([]); ax.tick_params(axis="y", length=0, pad=10)
[s.set_visible(False) for s in ax.spines.values()]
fig.savefig(OUT + "essex-street-names-most-common-2026.png", facecolor=BG); plt.close(fig)

# ---- 4. Point map: twelve festive names
W = [("Christmas Tree Crescent", "Rochford", "Hawkwell"), ("Christmas Field", "Braintree", "Sible Hedingham"), ("Noel Close", "Uttlesford", "Thaxted"), ("Carol Close", "Basildon", "Basildon"),
     ("Star Lane", "Brentwood", "Ingatestone"), ("Angel Lane", "Uttlesford", "Great Dunmow"), ("Holly Walk", "Castle Point", "Canvey Island"), ("Partridge Close", "Tendring", "Great Oakley"),
     ("Pear Tree Mead", "Harlow", "Harlow"), ("Snow Lane", "Uttlesford", "Stansted Mountfitchet"), ("Turkey Cock Lane", "Colchester", "Stanway"), ("Ivy Walk", "Castle Point", "Canvey Island")]
rows = list(csv.DictReader(gzip.open(sys.argv[1] + "/opennames_essex_rows.csv.gz", "rt", encoding="utf-8")))
pts = []
for n, a, pl in W:
    r = [r for r in rows if r["NAME1"] == n and r["LOCAL_TYPE"] == "Named Road" and (r["DISTRICT_BOROUGH"] or r["COUNTY_UNITARY"]) == a]
    assert len(r) == 1, (n, len(r)); pts.append((n, pl, float(r[0]["GEOMETRY_X"]), float(r[0]["GEOMETRY_Y"])))
# fit the page's map outline to the National Grid using the OS boundaries' own district extents
gj = json.load(open(sys.argv[1] + "/essex_boundaries_27700.geojson"))
import numpy as np
E2 = {}
for f in gj["features"]:
    p = np.array([q[:2] for poly in f["geometry"]["coordinates"] for q in poly[0]]); E2[f["properties"]["area"]] = p
P1, P2 = [], []
for dn, d in M["districts"].items():
    if dn in ("Tendring", "Maldon", "Rochford", "Southend-on-Sea", "Castle Point", "Thurrock", "Colchester", "Basildon"): continue   # tidal edges differ
    q = np.array([(float(x), float(y)) for x, y in re.findall(r"(-?[\d.]+)\s+(-?[\d.]+)", d)]); b = E2[dn]
    for fx, fy in ((np.min, np.min), (np.max, np.max)):
        P1.append((fx(b[:, 0]), (np.max if fy is np.min else np.min)(b[:, 1]))); P2.append((fx(q[:, 0]), fy(q[:, 1])))
P1 = np.array(P1); P2 = np.array(P2); G = np.c_[P1, np.ones(len(P1))]
C, res, _, _ = np.linalg.lstsq(G, P2, rcond=None); err = np.abs(G @ C - P2).max(); print("map fit, largest error in map units", round(float(err), 2))
tr = lambda x, y: (np.array([x, y, 1.0]) @ C)
fig = frame("The 12 streets of Christmas", "A dozen real Essex street names with a festive ring", size=(16, 13))
ax = mapax(fig, [0.03, 0.08, 0.94, 0.78])
for dn, d in M["districts"].items(): ax.add_patch(PathPatch(path_of(d), facecolor="#dfeee4", edgecolor=BG, lw=2.2))
LAB = {"Christmas Tree Crescent": (16, -14, "left"), "Christmas Field": (14, -12, "left"), "Noel Close": (14, -12, "left"), "Carol Close": (-14, -14, "right"), "Star Lane": (-14, -4, "right"), "Angel Lane": (14, 4, "left"),
       "Holly Walk and Ivy Walk": (14, 22, "left"), "Partridge Close": (-14, -6, "right"), "Pear Tree Mead": (14, 4, "left"), "Snow Lane": (14, -14, "left"), "Turkey Cock Lane": (14, 10, "left")}
for n, pl, x, y in pts:
    if n == "Ivy Walk": continue        # a few yards from Holly Walk: one star, one label
    if n == "Holly Walk": n = "Holly Walk and Ivy Walk"
    px, py = tr(x, y); dx, dy, ha = LAB[n]
    ax.plot(px, py, marker="*", ms=24, color=RED, mec=BG, mew=1.3, zorder=5)
    ax.text(px + dx, py + dy, n, ha=ha, va="center", fontsize=15, fontweight="bold", color=GREEN, zorder=6)
    ax.text(px + dx, py + dy + 13, pl, ha=ha, va="center", fontsize=12, color="#444", zorder=6)
fig.savefig(OUT + "essex-street-names-christmas-map-2026.png", facecolor=BG); plt.close(fig)
print("done", pts)
