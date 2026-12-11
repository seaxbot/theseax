# Charts for the 11 Dec 2026 weekend feature on Essex's long-term empty homes: a line (Essex long-term empty homes,
# 2004 to 2026), a shaded Essex map (long-term empty homes per 1,000 homes, October 2026) and dot pairs (each area,
# October 2025 and October 2026). Run from the repo root after tools/datadesk/emptyhomes_recount_2026_12.py.
# Map code from roads_charts_2026_12.py / hygiene_charts_2026_11.py.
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
D = json.load(open("data/emptyhomes/essex-2026.json")); A = D["areas"]; E = D["essex"]; G = D["england"]
BG = "#fbfbf9"; INK = "#1a1a1a"; MUTE = "#666"
SEQ = ["#dbe9f6", "#a9cbe8", "#6aa5d4", "#2f74b5", "#134a85"]
SRC = "Source: The Seax analysis of MHCLG Council Taxbase 2026 and Live Table 615 (long-term vacant dwellings), Open Government Licence"
OUT = "img/charts/"
def frame(title, sub, size=(16, 10.6), src=SRC):
    fig = plt.figure(figsize=size, dpi=100); fig.patch.set_facecolor(BG)
    fig.text(0.035, 0.925, title, fontsize=30, fontweight="bold", color="#111")
    fig.text(0.035, 0.875, sub, fontsize=17, color="#555")
    fig.text(0.035, 0.03, src, fontsize=11.5, color="#888")
    return fig

# ---- 1. Line: Essex long-term empty homes each October, 2004 to 2026
T = D["trend"]; yrs = sorted(T)
def line_panel(ax, labels_all=False, tick_every=None, skip=()):
    xs = [int(y) for y in yrs]; ys = [T[y] for y in yrs]
    ax.set_facecolor(BG)
    ax.plot(xs, ys, color=SEQ[3], lw=3.4, zorder=3)
    ax.scatter(xs, ys, s=55, color=SEQ[3], zorder=4, edgecolor=BG, linewidth=2)
    ax.scatter([2026], [T["2026"]], s=210, color=SEQ[4], zorder=5, edgecolor=BG, linewidth=2.5)
    lab = {2004, 2006, 2015, 2020, 2026} if not labels_all else set(xs)
    for x, y in zip(xs, ys):
        if x in lab and x not in skip:
            ax.text(x, y + 420, f"{y:,}", ha="center", fontsize=14, color=INK, fontweight="bold" if x == 2026 else "normal")
    ax.set_ylim(0, 12000); ax.set_xlim(2003.4, 2026.8)
    ax.set_yticks([0, 2000, 4000, 6000, 8000, 10000, 12000]); ax.set_yticklabels(["0", "2,000", "4,000", "6,000", "8,000", "10,000", "12,000"])
    tk = tick_every or [2004, 2008, 2012, 2016, 2020, 2026]
    ax.set_xticks(tk); ax.set_xticklabels([str(t) for t in tk], fontsize=13, color=MUTE)
    ax.tick_params(axis="y", labelsize=12.5, colors=MUTE, length=0); ax.tick_params(axis="x", length=0, pad=8)
    ax.grid(axis="y", color="#e6e6e6", lw=1); ax.set_axisbelow(True)
    [s.set_visible(False) for s in ax.spines.values()]
fig = frame("Essex's long-term empty homes pass 10,000",
            "Homes empty and substantially unfurnished for more than six months, in Essex's 14 council areas, each October")
ax = fig.add_axes([0.07, 0.13, 0.88, 0.66]); line_panel(ax, skip=(2015,))
ax.annotate("Low point:\n4,469 in 2015", xy=(2015, T["2015"]), xytext=(2012.6, 2300), fontsize=13, color=MUTE, ha="center",
            arrowprops=dict(arrowstyle="-", color="#999", lw=1.1))
fig.savefig(OUT + "essex-empty-homes-2004-2026-line.png", facecolor=BG); plt.close(fig)

# hero picture, 1200 x 655 (story and Weekend box) and 1200 x 630 (share card)
for name, hgt in (("essex-empty-homes-2026-wide", 6.55), ("essex-empty-homes-2026-og", 6.3)):
    fig = plt.figure(figsize=(12, hgt), dpi=100); fig.patch.set_facecolor(BG)
    fig.text(0.045, 0.88, "Long-term empty homes in Essex", fontsize=30, fontweight="bold", color="#111")
    fig.text(0.045, 0.815, "Empty for more than six months, each October", fontsize=17, color="#555")
    fig.text(0.045, 0.035, "The Seax  ·  Source: MHCLG council tax records", fontsize=12, color="#888")
    ax = fig.add_axes([0.08, 0.14, 0.88, 0.6]); line_panel(ax)
    fig.savefig("/tmp/" + name + ".png", facecolor=BG); plt.close(fig)
    Image.open("/tmp/" + name + ".png").convert("RGB").save("img/people/" + name + ".jpg", quality=90)

# ---- 2. Map: long-term empty homes per 1,000 homes, October 2026
src = open("index.html", encoding="utf-8").read()
M = json.loads(re.search(r"^const ESSEX_MAP = (.*?);\s*$", src, re.M).group(1))
NM = {"Southend-on-Sea": "Southend"}
def path_of(d):
    verts, codes = [], []
    for cmd, xs, ys in re.findall(r"([MLZ])\s*(-?[\d.]+)?\s*(-?[\d.]+)?", d):
        if cmd == "Z": verts.append(verts[-1] if verts else (0, 0)); codes.append(Path.CLOSEPOLY)
        else: verts.append((float(xs), float(ys))); codes.append(Path.MOVETO if cmd == "M" else Path.LINETO)
    return Path(verts, codes)
bins = [(0, 10, "Under 10"), (10, 12, "10 to 11.9"), (12, 14, "12 to 13.9"), (14, 16, "14 to 15.9"), (16, 999, "16 or more")]
def colour(p):
    for i, (lo, hi, _) in enumerate(bins):
        if lo <= p < hi: return SEQ[i]
fig = frame("Brentwood has the most long-term empty homes for its size",
            "Homes empty for more than six months for every 1,000 homes, by council area, October 2026", size=(16, 13))
ax = fig.add_axes([0.03, 0.15, 0.94, 0.70]); ax.set_facecolor(BG)
cent = M.get("centroids", {})
for dn, d in M["districts"].items():
    p = A[NM.get(dn, dn)]["per1000"]
    ax.add_patch(PathPatch(path_of(d), facecolor=colour(p), edgecolor=BG, lw=2.2))
xs = []; ys = []
for dn, d in M["districts"].items():
    for x, y in re.findall(r"(-?[\d.]+)\s+(-?[\d.]+)", d): xs.append(float(x)); ys.append(float(y))
ax.set_xlim(min(xs) - 10, max(xs) + 10); ax.set_ylim(max(ys) + 10, min(ys) - 10); ax.set_aspect("equal"); ax.axis("off")
OFF = {"Castle Point": (0, 0), "Southend-on-Sea": (14, 12), "Rochford": (10, -16), "Harlow": (0, -6), "Brentwood": (0, 0), "Maldon": (-25, 52)}
for dn in M["districts"]:
    nm = NM.get(dn, dn); p = A[nm]["per1000"]
    c = cent.get(dn)
    if not c: continue
    cx, cy = (c[0], c[1]) if isinstance(c, list) else (c["x"], c["y"])
    dx, dy = OFF.get(dn, (0, 0)); dark = colour(p) in SEQ[3:]
    if dn == "Castle Point":
        ax.annotate(f"Castle Point\n{p:.1f}", xy=(cx, cy), xytext=(cx + 70, cy + 58), ha="center", va="center", fontsize=12.5, fontweight="bold", color=INK,
                    arrowprops=dict(arrowstyle="-", color="#555", lw=1.2), linespacing=1.15)
        continue
    ax.text(cx + dx, cy + dy, f"{nm}\n{p:.1f}", ha="center", va="center", fontsize=13 if nm not in ("Harlow", "Southend") else 11.5,
            fontweight="bold", color="#fff" if dark else INK, linespacing=1.15)
fig.legend(handles=[Patch(color=SEQ[i], label=b[2]) for i, b in enumerate(bins)], loc="lower left", bbox_to_anchor=(0.05, 0.06), ncol=5, frameon=False, fontsize=14,
           title=f"Long-term empty homes per 1,000 homes (Essex {E['per1000']:.1f}, England {G['per1000']:.1f})", title_fontsize=14)
fig.savefig(OUT + "essex-empty-homes-map-2026.png", facecolor=BG); plt.close(fig)

# ---- 3. Dot pairs: each area, October 2025 and October 2026, sorted by change
order = sorted(A, key=lambda n: A[n]["change"])
fig = frame("Southend and Basildon saw the biggest rises", "Long-term empty homes in each council area, October 2025 and October 2026", size=(16, 12))
ax = fig.add_axes([0.17, 0.12, 0.76, 0.69]); ax.set_facecolor(BG)
for i, n in enumerate(order):
    a = A[n]; x0, x1 = a["lt2025"], a["lt"]
    col = SEQ[4] if x1 > x0 else ("#999" if x1 == x0 else "#c77d2e")
    ax.plot([x0, x1], [i, i], color=col, lw=3, zorder=2, alpha=0.8)
    ax.scatter([x0], [i], s=130, color="#fff", edgecolor="#888", linewidth=2, zorder=3)
    ax.scatter([x1], [i], s=150, color=col, edgecolor=BG, linewidth=1.5, zorder=4)
    sign = "+" if a["change"] > 0 else ""
    txt = f"{sign}{a['change']:,}" + (f" ({sign}{a['changePct']:.0f}%)" if a["change"] else " (no change)")
    ax.text(max(x0, x1) + 22, i, txt, va="center", fontsize=13, color=INK, fontweight="bold")
ax.set_yticks(range(len(order))); ax.set_yticklabels(order, fontsize=14.5, color=INK)
ax.set_xlim(250, 1300); ax.set_xticks([400, 600, 800, 1000, 1200]); ax.set_xticklabels(["400", "600", "800", "1,000", "1,200"])
ax.tick_params(axis="x", labelsize=12.5, colors=MUTE, length=0); ax.tick_params(axis="y", length=0, pad=10)
ax.grid(axis="x", color="#e6e6e6", lw=1); ax.set_axisbelow(True)
[s.set_visible(False) for s in ax.spines.values()]
fig.legend(handles=[Line2D([0], [0], marker="o", color="none", markerfacecolor="#fff", markeredgecolor="#888", markersize=12, markeredgewidth=2, label="October 2025"),
                    Line2D([0], [0], marker="o", color="none", markerfacecolor=SEQ[4], markersize=12, label="October 2026, higher"),
                    Line2D([0], [0], marker="o", color="none", markerfacecolor="#c77d2e", markersize=12, label="October 2026, lower")],
           loc="upper left", bbox_to_anchor=(0.03, 0.855), ncol=3, frameon=False, fontsize=14)
fig.savefig(OUT + "essex-empty-homes-change-2025-2026-dots.png", facecolor=BG); plt.close(fig)
print("done")
