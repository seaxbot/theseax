# Charts for the 4 Dec 2026 weekend schools feature: a shaded Essex map (share of pupils with grade 5+ in English and
# maths, by where they live), a strip of every state secondary, and the top 10 non-selective schools.
# Run from the repo root after tools/datadesk/schools_analysis_2026_12.py. Map code from roads_charts_2026_12.py.
import json, re, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Patch
from matplotlib.lines import Line2D
from matplotlib.path import Path
from matplotlib import font_manager as fm
for f in fm.findSystemFonts():
    if "Inter" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Inter"
D = json.load(open("data/schools/essex-gcse-2026.json")); A = D["districts"]; ENG = D["england"]["home"]["em5"]
BG = "#fbfbf9"; INK = "#1a1a1a"; MUTE = "#666"
SEQ = ["#e8eef8", "#b9cbe8", "#7c9fd3", "#3f6fb5", "#1b3f7a"]
SRC = "Source: The Seax analysis of Department for Education Key stage 4 performance 2025/26 (provisional), Open Government Licence"
OUT = "img/charts/"
def frame(title, sub, size=(16, 10.6)):
    fig = plt.figure(figsize=size, dpi=100); fig.patch.set_facecolor(BG)
    fig.text(0.035, 0.925, title, fontsize=30, fontweight="bold", color="#111")
    fig.text(0.035, 0.875, sub, fontsize=17, color="#555")
    fig.text(0.035, 0.03, SRC, fontsize=11.5, color="#888")
    return fig
# ---- 1. Map
src = open("index.html", encoding="utf-8").read()
M = json.loads(re.search(r"^const ESSEX_MAP = (.*?);\s*$", src, re.M).group(1))
NM = {"Southend-on-Sea": "Southend"}
def path_of(d):
    verts, codes = [], []
    for cmd, xs, ys in re.findall(r"([MLZ])\s*(-?[\d.]+)?\s*(-?[\d.]+)?", d):
        if cmd == "Z": verts.append(verts[-1] if verts else (0, 0)); codes.append(Path.CLOSEPOLY)
        else: verts.append((float(xs), float(ys))); codes.append(Path.MOVETO if cmd == "M" else Path.LINETO)
    return Path(verts, codes)
bins = [(0, 35, "Under 35%"), (35, 42, "35 to 41%"), (42, 47, "42 to 46%"), (47, 52, "47 to 51%"), (52, 101, "52% or more")]
def colour(p):
    for i, (lo, hi, _) in enumerate(bins):
        if lo <= round(p) < hi: return SEQ[i]
key = lambda dn: dn if dn in A else {"Southend": "Southend-on-Sea"}.get(dn, dn)
fig = frame("Where teenagers get the best GCSE results", "Pupils getting grade 5 or above in both English and maths in 2026, by the council area where they live", size=(16, 13))
ax = fig.add_axes([0.03, 0.15, 0.94, 0.70]); ax.set_facecolor(BG)
cent = M.get("centroids", {})
for dn, d in M["districts"].items():
    p = A[key(dn)]["home"]["em5"]
    ax.add_patch(PathPatch(path_of(d), facecolor=colour(p), edgecolor=BG, lw=2.2))
xs = []; ys = []
for dn, d in M["districts"].items():
    for x, y in re.findall(r"(-?[\d.]+)\s+(-?[\d.]+)", d): xs.append(float(x)); ys.append(float(y))
ax.set_xlim(min(xs) - 10, max(xs) + 10); ax.set_ylim(max(ys) + 10, min(ys) - 10); ax.set_aspect("equal"); ax.axis("off")
OFF = {"Southend-on-Sea": (14, 12), "Southend": (14, 12), "Rochford": (10, -16), "Harlow": (0, -6), "Maldon": (-25, 52)}
for dn in M["districts"]:
    nm = NM.get(key(dn), key(dn)); p = A[key(dn)]["home"]["em5"]
    c = cent.get(dn)
    if not c: continue
    cx, cy = (c[0], c[1]) if isinstance(c, list) else (c["x"], c["y"])
    dx, dy = OFF.get(dn, (0, 0)); dark = colour(p) in SEQ[3:]
    if dn == "Castle Point":
        ax.annotate(f"Castle Point\n{p:.0f}%", xy=(cx, cy), xytext=(cx + 70, cy + 58), ha="center", va="center", fontsize=12.5, fontweight="bold", color=INK,
                    arrowprops=dict(arrowstyle="-", color="#555", lw=1.2), linespacing=1.15)
        continue
    ax.text(cx + dx, cy + dy, f"{nm}\n{p:.0f}%", ha="center", va="center", fontsize=13 if nm not in ("Harlow", "Southend") else 11.5,
            fontweight="bold", color="#fff" if dark else INK, linespacing=1.15)
fig.legend(handles=[Patch(color=SEQ[i], label=b[2]) for i, b in enumerate(bins)], loc="lower left", bbox_to_anchor=(0.05, 0.06), ncol=5, frameon=False, fontsize=14,
           title=f"Grade 5 or above in English and maths (England average {ENG:.0f}%)", title_fontsize=14)
fig.savefig(OUT + "essex-gcse-2026-map.png", facecolor=BG); plt.close(fig)
# ---- 2. Strip: every state secondary
S = [s for s in D["schools"] if s["em5"] is not None]
fig = frame("Grammar schools sit far above the rest", f"Pupils getting grade 5 or above in English and maths in 2026, each dot one of {len(S)} state secondaries in Essex, Southend and Thurrock", size=(16, 9.4))
ax = fig.add_axes([0.06, 0.14, 0.9, 0.6]); ax.set_facecolor(BG)
import random; random.seed(4)
for s in S:
    y = random.uniform(-0.32, 0.32)
    ax.scatter(s["em5"], y, s=150 if s["selective"] else 95, color="#c8102e" if s["selective"] else "#3f6fb5", alpha=0.9, edgecolor=BG, lw=1.2, zorder=3)
ax.axvline(ENG, color=INK, lw=2, ls=(0, (4, 3)), zorder=2)
ax.text(ENG + 0.8, 0.47, f"England average {ENG:.1f}%", fontsize=14, color=INK, fontweight="bold")
ax.set_ylim(-0.6, 0.6); ax.set_yticks([]); ax.set_xlim(0, 100)
ax.set_xticks(range(0, 101, 10)); ax.set_xticklabels([f"{x}%" for x in range(0, 101, 10)], fontsize=13, color=MUTE)
[sp.set_visible(False) for sp in ax.spines.values()]; ax.tick_params(length=0)
ax.legend(handles=[Line2D([], [], marker="o", ls="", color="#c8102e", markersize=12, label="Grammar (selective) schools"),
                   Line2D([], [], marker="o", ls="", color="#3f6fb5", markersize=10, label="Other state secondaries")],
          loc="upper left", bbox_to_anchor=(0, 1.1), ncol=2, frameon=False, fontsize=14)
fig.savefig(OUT + "essex-gcse-2026-every-school.png", facecolor=BG); plt.close(fig)
# ---- 3. Top 10 non-selective
T = [s for s in S if not s["selective"]][:10]
fig = frame("The top 10 comprehensives", "Non-selective state schools in Essex, Southend and Thurrock with the highest average GCSE score (Attainment 8) in 2026", size=(16, 10.6))
ax = fig.add_axes([0.36, 0.13, 0.58, 0.68]); ax.set_facecolor(BG)
y = list(range(len(T)))[::-1]
ax.barh(y, [s["a8"] for s in T], color="#3f6fb5", height=0.62)
ax.axvline(D["england"]["school"]["a8"], color=INK, lw=2, ls=(0, (4, 3)))
ax.text(D["england"]["school"]["a8"] + 0.4, len(T) - 0.35, f"England {D['england']['school']['a8']}", fontsize=13, color=INK, fontweight="bold")
for yy, s in zip(y, T):
    ax.text(s["a8"] + 0.5, yy, f"{s['a8']:.1f}", va="center", fontsize=14, fontweight="bold", color=INK)
    town = s["address"].split(",")[-2].strip() if s["address"].count(",") >= 2 else s["la"]
    ax.text(-0.8, yy, f"{s['name']}", ha="right", va="center", fontsize=14, color=INK)
ax.set_xlim(0, 70); ax.set_yticks([]); ax.tick_params(length=0, labelsize=12, colors=MUTE)
[sp.set_visible(False) for sp in ax.spines.values()]
fig.savefig(OUT + "essex-gcse-2026-top-comprehensives.png", facecolor=BG); plt.close(fig)
print("ok")
