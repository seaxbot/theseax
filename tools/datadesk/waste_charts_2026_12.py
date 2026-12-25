# Charts for the 25 Dec 2026 weekend feature on Essex recycling and fly-tipping: a shaded Essex map (household recycling
# rate 2024/25 by council area), dot pairs (each area, 2014/15 and 2024/25) and a line (fly-tips recorded by Essex's 14
# councils, 2012/13 to 2024/25). Run from the repo root after tools/datadesk/waste_recount_2026_12.py.
# Map code from emptyhomes_charts_2026_12.py / hygiene_charts_2026_11.py.
import json, re, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Patch
from matplotlib.path import Path
from matplotlib.lines import Line2D
from matplotlib import font_manager as fm
from PIL import Image
for f in fm.findSystemFonts():
    if "Inter" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Inter"
D = json.load(open("data/waste/essex-2026.json")); A = D["areas"]; G = D["england"]; GE = D["greaterEssex"]
BG = "#fbfbf9"; INK = "#1a1a1a"; MUTE = "#666"
SEQ = ["#e0f0e3", "#b3dbbb", "#74bb84", "#3a8f52", "#1d5e33"]
SRC = "Source: The Seax analysis of Defra local authority collected waste statistics 2024/25, Open Government Licence"
SRCF = "Source: The Seax analysis of Defra fly-tipping statistics for England 2024/25, Open Government Licence"
OUT = "img/charts/"
def frame(title, sub, size=(16, 10.6), src=SRC):
    fig = plt.figure(figsize=size, dpi=100); fig.patch.set_facecolor(BG)
    fig.text(0.035, 0.925, title, fontsize=30, fontweight="bold", color="#111")
    fig.text(0.035, 0.875, sub, fontsize=17, color="#555")
    fig.text(0.035, 0.03, src, fontsize=11.5, color="#888")
    return fig

# ---- 1. Map: share of household waste sent for recycling, reuse or composting, 2024/25
src = open("index.html", encoding="utf-8").read()
M = json.loads(re.search(r"^const ESSEX_MAP = (.*?);\s*$", src, re.M).group(1))
NM = {"Southend-on-Sea": "Southend"}
def path_of(d):
    verts, codes = [], []
    for cmd, xs, ys in re.findall(r"([MLZ])\s*(-?[\d.]+)?\s*(-?[\d.]+)?", d):
        if cmd == "Z": verts.append(verts[-1] if verts else (0, 0)); codes.append(Path.CLOSEPOLY)
        else: verts.append((float(xs), float(ys))); codes.append(Path.MOVETO if cmd == "M" else Path.LINETO)
    return Path(verts, codes)
bins = [(0, 40, "Under 40%"), (40, 45, "40% to 44.9%"), (45, 50, "45% to 49.9%"), (50, 55, "50% to 54.9%"), (55, 101, "55% or more")]
def colour(p):
    for i, (lo, hi, _) in enumerate(bins):
        if lo <= p < hi: return SEQ[i]
def draw_map(ax, fs=13, small=11.5, labels=True):
    ax.set_facecolor(BG)
    cent = M.get("centroids", {})
    for dn, d in M["districts"].items():
        ax.add_patch(PathPatch(path_of(d), facecolor=colour(A[NM.get(dn, dn)]["rate"]), edgecolor=BG, lw=2.2))
    xs = []; ys = []
    for dn, d in M["districts"].items():
        for x, y in re.findall(r"(-?[\d.]+)\s+(-?[\d.]+)", d): xs.append(float(x)); ys.append(float(y))
    ax.set_xlim(min(xs) - 10, max(xs) + 10); ax.set_ylim(max(ys) + 10, min(ys) - 10); ax.set_aspect("equal"); ax.axis("off")
    if not labels: return
    OFF = {"Southend-on-Sea": (14, 12), "Rochford": (10, -16), "Harlow": (0, -6), "Maldon": (-25, 52)}
    for dn in M["districts"]:
        nm = NM.get(dn, dn); p = A[nm]["rate"]; c = cent.get(dn)
        if not c: continue
        cx, cy = (c[0], c[1]) if isinstance(c, list) else (c["x"], c["y"])
        dx, dy = OFF.get(dn, (0, 0)); dark = colour(p) in SEQ[3:]
        if dn == "Castle Point":
            ax.annotate(f"Castle Point\n{p:.1f}%", xy=(cx, cy), xytext=(cx + 70, cy + 58), ha="center", va="center", fontsize=fs - 0.5, fontweight="bold", color=INK,
                        arrowprops=dict(arrowstyle="-", color="#555", lw=1.2), linespacing=1.15)
            continue
        ax.text(cx + dx, cy + dy, f"{nm}\n{p:.1f}%", ha="center", va="center", fontsize=fs if nm not in ("Harlow", "Southend") else small,
                fontweight="bold", color="#fff" if dark else INK, linespacing=1.15)
fig = frame("Maldon and Rochford recycle the most, Brentwood the least",
            "Share of household waste sent for recycling, reuse or composting, by council area, April 2024 to March 2025", size=(16, 13))
ax = fig.add_axes([0.03, 0.15, 0.94, 0.70]); draw_map(ax)
fig.legend(handles=[Patch(color=SEQ[i], label=b[2]) for i, b in enumerate(bins)], loc="lower left", bbox_to_anchor=(0.05, 0.06), ncol=5, frameon=False, fontsize=14,
           title=f"Household waste recycled (England {G['rate']:.1f}%). District figures cover what council bin crews collect.", title_fontsize=14)
fig.savefig(OUT + "essex-recycling-map-2024-25.png", facecolor=BG); plt.close(fig)

# hero pictures, 1200 x 655 (story and Weekend box) and 1200 x 630 (share card)
for name, hgt in (("essex-recycling-2024-25-wide", 6.55), ("essex-recycling-2024-25-og", 6.3)):
    fig = plt.figure(figsize=(12, hgt), dpi=100); fig.patch.set_facecolor(BG)
    fig.text(0.045, 0.87, "How much does", fontsize=30, fontweight="bold", color="#111")
    fig.text(0.045, 0.78, "your council recycle?", fontsize=30, fontweight="bold", color="#111")
    fig.text(0.045, 0.70, "Share of household waste recycled,", fontsize=16, color="#555")
    fig.text(0.045, 0.655, "April 2024 to March 2025", fontsize=16, color="#555")
    for i, b in enumerate(bins):
        y = 0.53 - i * 0.065
        fig.patches.append(plt.Rectangle((0.045, y), 0.03, 0.045, transform=fig.transFigure, color=SEQ[i]))
        fig.text(0.085, y + 0.008, b[2], fontsize=14, color=INK)
    fig.text(0.045, 0.035, "The Seax  ·  Source: Defra", fontsize=12, color="#888")
    ax = fig.add_axes([0.43, 0.03, 0.56, 0.94]); draw_map(ax, fs=9.5, small=8)
    fig.savefig("/tmp/" + name + ".png", facecolor=BG); plt.close(fig)
    Image.open("/tmp/" + name + ".png").convert("RGB").save("img/people/" + name + ".jpg", quality=90)

# ---- 2. Dot pairs: each area, 2014/15 and 2024/25, sorted by change
order = sorted(A, key=lambda n: A[n]["chg10yr"])
fig = frame("Nine of Essex's 14 areas recycle a smaller share than 10 years ago",
            "Share of household waste sent for recycling, reuse or composting, 2014/15 and 2024/25", size=(16, 12))
ax = fig.add_axes([0.17, 0.12, 0.76, 0.69]); ax.set_facecolor(BG)
DOWN = "#c77d2e"; UP = SEQ[4]
for i, n in enumerate(order):
    a = A[n]; x0, x1 = a["rate1415"], a["rate"]
    col = UP if x1 > x0 else DOWN
    ax.plot([x0, x1], [i, i], color=col, lw=3, zorder=2, alpha=0.8)
    ax.scatter([x0], [i], s=130, color="#fff", edgecolor="#888", linewidth=2, zorder=3)
    ax.scatter([x1], [i], s=150, color=col, edgecolor=BG, linewidth=1.5, zorder=4)
    sign = "+" if a["chg10yr"] > 0 else ""
    ax.text(max(x0, x1) + 0.8, i, f"{sign}{a['chg10yr']:.1f} points", va="center", fontsize=13, color=INK, fontweight="bold")
ax.axvline(G["rate"], color="#999", lw=1.2, ls="--", zorder=1)
ax.text(G["rate"], len(order) - 0.3, f"England 2024/25: {G['rate']:.1f}%", ha="center", fontsize=12.5, color=MUTE)
ax.set_yticks(range(len(order))); ax.set_yticklabels(order, fontsize=14.5, color=INK)
ax.set_xlim(24, 74); ax.set_xticks([30, 40, 50, 60, 70]); ax.set_xticklabels(["30%", "40%", "50%", "60%", "70%"])
ax.set_ylim(-0.6, len(order) + 0.2)
ax.tick_params(axis="x", labelsize=12.5, colors=MUTE, length=0); ax.tick_params(axis="y", length=0, pad=10)
ax.grid(axis="x", color="#e6e6e6", lw=1); ax.set_axisbelow(True)
[s.set_visible(False) for s in ax.spines.values()]
fig.legend(handles=[Line2D([0], [0], marker="o", color="none", markerfacecolor="#fff", markeredgecolor="#888", markersize=12, markeredgewidth=2, label="2014/15"),
                    Line2D([0], [0], marker="o", color="none", markerfacecolor=UP, markersize=12, label="2024/25, higher"),
                    Line2D([0], [0], marker="o", color="none", markerfacecolor=DOWN, markersize=12, label="2024/25, lower")],
           loc="upper left", bbox_to_anchor=(0.03, 0.855), ncol=3, frameon=False, fontsize=14)
fig.savefig(OUT + "essex-recycling-2014-15-2024-25-dots.png", facecolor=BG); plt.close(fig)

# ---- 3. Line: fly-tips recorded by Essex's 14 councils each year (2016/17 left out: Thurrock reported no figure)
tot = {}
for y in A["Basildon"]["flyTrend"]:
    if all(y in A[n]["flyTrend"] for n in A): tot[y] = sum(A[n]["flyTrend"][y] for n in A)
col = {y: A["Colchester"]["flyTrend"][y] for y in tot}
yrs = sorted(tot); xs = [int(y[:4]) for y in yrs]
fig = frame("Essex fly-tips hit their highest level in 13 years of records",
            "Fly-tipping incidents recorded by Essex's 14 councils each year, April to March. Most of the latest rise was in Colchester.", src=SRCF)
ax = fig.add_axes([0.08, 0.13, 0.87, 0.66]); ax.set_facecolor(BG)
rest = [tot[y] - col[y] for y in yrs]
ax.plot(xs, [tot[y] for y in yrs], color=SEQ[4], lw=3.4, zorder=3, label="All 14 councils")
ax.scatter(xs, [tot[y] for y in yrs], s=55, color=SEQ[4], zorder=4, edgecolor=BG, linewidth=2)
ax.plot(xs, rest, color="#8aa", lw=2.4, ls="--", zorder=3, label="Without Colchester")
ax.scatter(xs, rest, s=40, color="#8aa", zorder=4, edgecolor=BG, linewidth=1.5)
for y in (yrs[0], "2014/15", "2023/24", "2024/25"):
    x = int(y[:4]); ax.text(x, tot[y] + 700, f"{tot[y]:,}", ha="center", fontsize=14, color=INK, fontweight="bold" if y == "2024/25" else "normal")
ax.text(xs[-1] + 0.15, rest[-1] - 1300, f"{rest[-1]:,}", ha="center", fontsize=13, color="#577")
ax.set_ylim(0, 32000); ax.set_xlim(xs[0] - 0.6, xs[-1] + 0.6)
ax.set_yticks(range(0, 32001, 5000)); ax.set_yticklabels([f"{v:,}" for v in range(0, 32001, 5000)])
ax.set_xticks(xs)
ax.set_xticklabels([f"{x}/{str(x + 1)[2:]}" for x in ax.get_xticks().astype(int)], fontsize=11.5, color=MUTE)
ax.tick_params(axis="y", labelsize=12.5, colors=MUTE, length=0); ax.tick_params(axis="x", length=0, pad=8)
ax.grid(axis="y", color="#e6e6e6", lw=1); ax.set_axisbelow(True)
[s.set_visible(False) for s in ax.spines.values()]
ax.legend(loc="upper left", frameon=False, fontsize=14)
fig.text(0.08, 0.06, "2016/17 is left out because Thurrock Council reported no figure that year.", fontsize=12.5, color=MUTE)
fig.savefig(OUT + "essex-fly-tipping-2012-13-2024-25-line.png", facecolor=BG); plt.close(fig)
print("done", {y: (tot[y], col[y]) for y in yrs})
