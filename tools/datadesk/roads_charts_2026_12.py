# Charts for the 4 Dec 2026 weekend feature on Essex road casualties: a line (deaths and serious injuries, 2016 to 2025),
# a shaded Essex map (killed or seriously injured per 100,000 residents) and a grid of 100 (who was hurt in 2025).
# Run from the repo root after tools/datadesk/roads_analysis_2026_12.py. Map and grid code from hygiene_charts_2026_11.py.
import json, re, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle, Patch
from matplotlib.path import Path
from matplotlib import font_manager as fm
for f in fm.findSystemFonts():
    if "Inter" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Inter"
D = json.load(open("data/roads/essex-2025.json")); A = D["areas"]; E = D["essex"]
BG = "#fbfbf9"; INK = "#1a1a1a"; MUTE = "#666"
SEQ = ["#fde4d8", "#f8b49a", "#ee7f5e", "#d14b33", "#9c2316"]
SRC = "Source: The Seax analysis of Department for Transport road casualty statistics (STATS19) and ONS population estimates, Open Government Licence"
OUT = "img/charts/"
def frame(title, sub, size=(16, 10.6), src=SRC):
    fig = plt.figure(figsize=size, dpi=100); fig.patch.set_facecolor(BG)
    fig.text(0.035, 0.925, title, fontsize=30, fontweight="bold", color="#111")
    fig.text(0.035, 0.875, sub, fontsize=17, color="#555")
    fig.text(0.035, 0.03, src, fontsize=11.5, color="#888")
    return fig

# ---- 1. Line: ten years of deaths and of people killed or seriously injured (two panels, one axis each)
K = D["dfTpublishedKilled"]; S = D["dfTpublishedKSI_unadjusted"]; yrs = sorted(K)
def line_panel(ax, series, colour, label_every=True, ymin=0, ymax=None):
    xs = [int(y) for y in yrs]; ys = [series[y] for y in yrs]
    ax.set_facecolor(BG)
    ax.plot(xs, ys, color=colour, lw=3.2, zorder=3)
    ax.scatter(xs, ys, s=70, color=colour, zorder=4, edgecolor=BG, linewidth=2)
    ax.scatter([2025], [series["2025"]], s=200, color=colour, zorder=5, edgecolor=BG, linewidth=2.5)
    for x, y in zip(xs, ys):
        if label_every or x in (2016, 2025):
            ax.text(x, y + (ymax - ymin) * 0.045, f"{y:,}", ha="center", fontsize=13.5, color=INK, fontweight="bold" if x == 2025 else "normal")
    ax.set_ylim(ymin, ymax); ax.set_xlim(2015.5, 2025.6)
    ax.set_xticks(xs); ax.set_xticklabels([str(x) if x in (2016, 2019, 2022, 2025) else "" for x in xs], fontsize=13, color=MUTE)
    ax.tick_params(axis="y", labelsize=12.5, colors=MUTE, length=0); ax.tick_params(axis="x", length=0, pad=8)
    ax.grid(axis="y", color="#e6e6e6", lw=1); ax.set_axisbelow(True)
    [s.set_visible(False) for s in ax.spines.values()]
fig = frame("Essex road deaths at their highest since 2016",
            "People killed, and people killed or seriously injured, on roads in Essex, Southend and Thurrock each year",
            src="Source: Department for Transport, reported road casualties by local authority (RAS0403), published November 2026, Open Government Licence")
ax1 = fig.add_axes([0.06, 0.14, 0.40, 0.62]); line_panel(ax1, K, SEQ[4], True, 0, 75)
fig.text(0.06, 0.79, "Killed", fontsize=19, fontweight="bold", color=INK)
ax2 = fig.add_axes([0.56, 0.14, 0.40, 0.62]); line_panel(ax2, S, SEQ[3], False, 0, 1200)
ax2.set_yticks([0, 300, 600, 900, 1200]); ax2.set_yticklabels(["0", "300", "600", "900", "1,200"])
fig.text(0.56, 0.79, "Killed or seriously injured", fontsize=19, fontweight="bold", color=INK)
fig.savefig(OUT + "essex-road-deaths-2016-2025-line.png", facecolor=BG); plt.close(fig)

# hero picture, 1200 x 655 (story and Weekend box) and 1200 x 630 (share card): the deaths line on its own
for name, hgt in (("essex-road-deaths-2016-2025-wide", 6.55), ("essex-road-deaths-2016-2025-og", 6.3)):
    fig = plt.figure(figsize=(12, hgt), dpi=100); fig.patch.set_facecolor(BG)
    fig.text(0.045, 0.88, "Killed on Essex roads", fontsize=30, fontweight="bold", color="#111")
    fig.text(0.045, 0.815, "Essex, Southend and Thurrock, each year", fontsize=17, color="#555")
    fig.text(0.045, 0.035, "The Seax  ·  Source: Department for Transport", fontsize=12, color="#888")
    ax = fig.add_axes([0.06, 0.14, 0.9, 0.6]); line_panel(ax, K, SEQ[4], True, 0, 75)
    ax.set_xticklabels([str(int(y)) for y in yrs], fontsize=13, color=MUTE)
    fig.savefig("/tmp/" + name + ".png", facecolor=BG); plt.close(fig)
    from PIL import Image
    Image.open("/tmp/" + name + ".png").convert("RGB").save("img/people/" + name + ".jpg", quality=90)

# ---- 2. Map: killed or seriously injured per 100,000 residents a year, 2021 to 2025
src = open("index.html", encoding="utf-8").read()
M = json.loads(re.search(r"^const ESSEX_MAP = (.*?);\s*$", src, re.M).group(1))
NM = {"Southend-on-Sea": "Southend"}
def path_of(d):
    verts, codes = [], []
    for cmd, xs, ys in re.findall(r"([MLZ])\s*(-?[\d.]+)?\s*(-?[\d.]+)?", d):
        if cmd == "Z": verts.append(verts[-1] if verts else (0, 0)); codes.append(Path.CLOSEPOLY)
        else: verts.append((float(xs), float(ys))); codes.append(Path.MOVETO if cmd == "M" else Path.LINETO)
    return Path(verts, codes)
bins = [(0, 35, "Under 35"), (35, 45, "35 to 44"), (45, 55, "45 to 54"), (55, 65, "55 to 64"), (65, 999, "65 or more")]
def colour(p):
    for i, (lo, hi, _) in enumerate(bins):
        if lo <= p < hi: return SEQ[i]
fig = frame("Where serious crashes hit hardest", "People killed or seriously injured each year per 100,000 residents, by council area where the crash happened, 2021 to 2025", size=(16, 13))
ax = fig.add_axes([0.03, 0.15, 0.94, 0.70]); ax.set_facecolor(BG)
cent = M.get("centroids", {})
for dn, d in M["districts"].items():
    p = A[NM.get(dn, dn)]["rate"]
    ax.add_patch(PathPatch(path_of(d), facecolor=colour(p), edgecolor=BG, lw=2.2))
xs = []; ys = []
for dn, d in M["districts"].items():
    for x, y in re.findall(r"(-?[\d.]+)\s+(-?[\d.]+)", d): xs.append(float(x)); ys.append(float(y))
ax.set_xlim(min(xs) - 10, max(xs) + 10); ax.set_ylim(max(ys) + 10, min(ys) - 10); ax.set_aspect("equal"); ax.axis("off")
OFF = {"Castle Point": (0, 0), "Southend-on-Sea": (14, 12), "Rochford": (10, -16), "Harlow": (0, -6), "Brentwood": (0, 0), "Maldon": (-25, 52)}
for dn in M["districts"]:
    nm = NM.get(dn, dn); p = A[nm]["rate"]
    c = cent.get(dn)
    if not c: continue
    cx, cy = (c[0], c[1]) if isinstance(c, list) else (c["x"], c["y"])
    dx, dy = OFF.get(dn, (0, 0)); dark = colour(p) in SEQ[3:]
    if dn == "Castle Point":
        ax.annotate(f"Castle Point\n{p:.0f}", xy=(cx, cy), xytext=(cx + 70, cy + 58), ha="center", va="center", fontsize=12.5, fontweight="bold", color=INK,
                    arrowprops=dict(arrowstyle="-", color="#555", lw=1.2), linespacing=1.15)
        continue
    ax.text(cx + dx, cy + dy, f"{nm}\n{p:.0f}", ha="center", va="center", fontsize=13 if nm not in ("Harlow", "Southend") else 11.5,
            fontweight="bold", color="#fff" if dark else INK, linespacing=1.15)
fig.legend(handles=[Patch(color=SEQ[i], label=b[2]) for i, b in enumerate(bins)], loc="lower left", bbox_to_anchor=(0.05, 0.06), ncol=5, frameon=False, fontsize=14,
           title=f"Killed or seriously injured per 100,000 residents a year (Essex {E['rate']:.0f})", title_fontsize=14)
fig.savefig(OUT + "essex-road-casualties-map-2021-2025.png", facecolor=BG); plt.close(fig)

# ---- 3. Grid of 100: who was killed or seriously injured in 2025
U = E["users2025"]; keys = ["Car", "Motorbike", "Walking", "Cycling", "Other"]
n = sum(U[k] for k in keys); raw = [U[k] * 100 / n for k in keys]; fl = [int(x) for x in raw]
for i in sorted(range(len(raw)), key=lambda i: -(raw[i] - fl[i]))[:100 - sum(fl)]: fl[i] += 1
CAT = {"Car": "#2a6fb0", "Motorbike": "#e07b00", "Walking": "#2a9d8f", "Cycling": "#8e5bb5", "Other": "#b07a3a"}
LAB = {"Car": "in cars or taxis", "Motorbike": "on motorbikes", "Walking": "walking", "Cycling": "cycling", "Other": "in vans, lorries, buses and other vehicles"}
fig = frame(f"Out of every 100 badly hurt, {fl[1]} were on motorbikes", f"People killed or seriously injured on Essex roads in 2025, each square one in every hundred ({n:,} people in all)")
ax = fig.add_axes([0.05, 0.13, 0.5, 0.7]); ax.set_facecolor(BG)
seq = [k for k, c in zip(keys, fl) for _ in range(c)]
for i, k in enumerate(seq):
    col, row = i % 10, i // 10
    ax.add_patch(Rectangle((col, 9 - row), 0.86, 0.86, color=CAT[k], lw=0))
ax.set_xlim(-0.1, 10); ax.set_ylim(-0.1, 10); ax.set_aspect("equal"); ax.axis("off")
for j, (k, c) in enumerate(zip(keys, fl)):
    y = 0.74 - j * 0.12
    fig.patches.append(Rectangle((0.6, y - 0.005), 0.022, 0.034, color=CAT[k], transform=fig.transFigure, figure=fig))
    fig.text(0.635, y, f"{c}", fontsize=30, fontweight="bold", color=INK, va="bottom")
    fig.text(0.69, y + 0.004, LAB[k], fontsize=16, color=INK, va="bottom")
    fig.text(0.69, y - 0.032, f"{U[k]:,} people", fontsize=13, color=MUTE, va="bottom")
fig.savefig(OUT + "essex-road-casualties-who-2025-grid.png", facecolor=BG); plt.close(fig)
print("per100", dict(zip(keys, fl)), "n", n)
