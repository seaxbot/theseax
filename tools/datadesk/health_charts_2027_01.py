# Charts for the 1 Jan 2027 weekend feature (New Year health check by Essex council area): a shaded Essex map (adult
# smoking 2023 to 2025), dot pairs (smoking 2019 to 2021 and 2023 to 2025) and a colour-coded table (four measures,
# each area against England). Run from the repo root after tools/datadesk/health_recount_2027_01.py.
# Map code from waste_charts_2026_12.py / hygiene_charts_2026_11.py.
import json, re, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Patch, FancyBboxPatch
from matplotlib.path import Path
from matplotlib.lines import Line2D
from matplotlib import font_manager as fm
from PIL import Image
for f in fm.findSystemFonts():
    if "Inter" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Inter"
D = json.load(open("data/health/essex-2027.json")); A = D["areas"]; G = D["england"]; C = D["essexCC"]
BG = "#fbfbf9"; INK = "#1a1a1a"; MUTE = "#666"
SEQ = ["#e6eaf4", "#bfc9e3", "#8c9dcc", "#5a6fae", "#2f4484"]
SRC = "Source: The Seax analysis of OHID Fingertips data (ONS Annual Population Survey), Open Government Licence"
SRC3 = "Source: The Seax analysis of OHID Fingertips data (ONS Annual Population Survey; Sport England Active Lives; NHS hospital admissions), Open Government Licence"
OUT = "img/charts/"
def frame(title, sub, size=(16, 10.6), src=SRC):
    fig = plt.figure(figsize=size, dpi=100); fig.patch.set_facecolor(BG)
    fig.text(0.035, 0.925, title, fontsize=30, fontweight="bold", color="#111")
    fig.text(0.035, 0.875, sub, fontsize=17, color="#555")
    fig.text(0.035, 0.03, src, fontsize=11.5, color="#888")
    return fig

# ---- 1. Map: adult smoking, 2023 to 2025
src = open("index.html", encoding="utf-8").read()
M = json.loads(re.search(r"^const ESSEX_MAP = (.*?);\s*$", src, re.M).group(1))
NM = {"Southend-on-Sea": "Southend"}
def path_of(d):
    verts, codes = [], []
    for cmd, xs, ys in re.findall(r"([MLZ])\s*(-?[\d.]+)?\s*(-?[\d.]+)?", d):
        if cmd == "Z": verts.append(verts[-1] if verts else (0, 0)); codes.append(Path.CLOSEPOLY)
        else: verts.append((float(xs), float(ys))); codes.append(Path.MOVETO if cmd == "M" else Path.LINETO)
    return Path(verts, codes)
bins = [(0, 5, "Under 5%"), (5, 8, "5% to 7.9%"), (8, 10, "8% to 9.9%"), (10, 12, "10% to 11.9%"), (12, 101, "12% or more")]
def colour(p):
    for i, (lo, hi, _) in enumerate(bins):
        if lo <= p < hi: return SEQ[i]
def draw_map(ax, fs=13, small=11.5, labels=True):
    ax.set_facecolor(BG)
    cent = M.get("centroids", {})
    for dn, d in M["districts"].items():
        ax.add_patch(PathPatch(path_of(d), facecolor=colour(A[NM.get(dn, dn)]["smoke"]["v"]), edgecolor=BG, lw=2.2))
    xs = []; ys = []
    for dn, d in M["districts"].items():
        for x, y in re.findall(r"(-?[\d.]+)\s+(-?[\d.]+)", d): xs.append(float(x)); ys.append(float(y))
    ax.set_xlim(min(xs) - 10, max(xs) + 10); ax.set_ylim(max(ys) + 10, min(ys) - 10); ax.set_aspect("equal"); ax.axis("off")
    if not labels: return
    OFF = {"Southend-on-Sea": (14, 12), "Rochford": (10, -16), "Harlow": (0, -6), "Maldon": (-25, 52), "Tendring": (-22, 0)}
    for dn in M["districts"]:
        nm = NM.get(dn, dn); p = A[nm]["smoke"]["v"]; c = cent.get(dn)
        if not c: continue
        cx, cy = (c[0], c[1]) if isinstance(c, list) else (c["x"], c["y"])
        dx, dy = OFF.get(dn, (0, 0)); dark = colour(p) in SEQ[3:]
        if dn == "Harlow":
            ax.annotate(f"Harlow\n{p:.1f}%", xy=(cx, cy), xytext=(cx - 20, cy - 62), ha="center", va="center", fontsize=fs - 0.5, fontweight="bold", color=INK,
                        arrowprops=dict(arrowstyle="-", color="#555", lw=1.2), linespacing=1.15)
            continue
        if dn == "Castle Point":
            ax.annotate(f"Castle Point\n{p:.1f}%", xy=(cx, cy), xytext=(cx + 70, cy + 58), ha="center", va="center", fontsize=fs - 0.5, fontweight="bold", color=INK,
                        arrowprops=dict(arrowstyle="-", color="#555", lw=1.2), linespacing=1.15)
            continue
        ax.text(cx + dx, cy + dy, f"{nm}\n{p:.1f}%", ha="center", va="center", fontsize=fs if nm not in ("Harlow", "Southend") else small,
                fontweight="bold", color="#fff" if dark else INK, linespacing=1.15)
fig = frame("Uttlesford, Thurrock and Tendring have the highest smoking rates",
            "Share of adults who smoke, by council area, 2023 to 2025 combined. Survey estimates: see the story for the margins of error.", size=(16, 13))
ax = fig.add_axes([0.03, 0.15, 0.94, 0.70]); draw_map(ax)
fig.legend(handles=[Patch(color=SEQ[i], label=b[2]) for i, b in enumerate(bins)], loc="lower left", bbox_to_anchor=(0.05, 0.06), ncol=5, frameon=False, fontsize=14,
           title=f"Adults who smoke (England {G['smoke']['v']:.1f}%, Essex County Council area {C['smoke']['v']:.1f}%)", title_fontsize=14)
fig.savefig(OUT + "essex-smoking-map-2023-25.png", facecolor=BG); plt.close(fig)

# ---- 2. Dot pairs: smoking 2019 to 2021 and 2023 to 2025
order = sorted(A, key=lambda n: A[n]["smoke"]["v"])
fig = frame("Smoking has fallen in 13 of Essex's 14 council areas",
            "Share of adults who smoke, 2019 to 2021 and 2023 to 2025 (three years combined each time)", size=(16, 12))
ax = fig.add_axes([0.17, 0.12, 0.76, 0.69]); ax.set_facecolor(BG)
DOWN = SEQ[4]; UP = "#c77d2e"
for i, n in enumerate(order):
    a = A[n]; x0, x1 = a["smoke1921"]["v"], a["smoke"]["v"]; ch = round(x1 - x0, 1)
    col = UP if x1 > x0 else DOWN
    ax.plot([x0, x1], [i, i], color=col, lw=3, zorder=2, alpha=0.8)
    ax.scatter([x0], [i], s=130, color="#fff", edgecolor="#888", linewidth=2, zorder=3)
    ax.scatter([x1], [i], s=150, color=col, edgecolor=BG, linewidth=1.5, zorder=4)
    ax.text(max(x0, x1) + 0.35, i, f"{'+' if ch > 0 else ''}{ch:.1f} points", va="center", fontsize=13, color=INK, fontweight="bold")
ax.axvline(G["smoke"]["v"], color="#999", lw=1.2, ls="--", zorder=1)
ax.text(G["smoke"]["v"], len(order) - 0.3, f"England 2023 to 2025: {G['smoke']['v']:.1f}%", ha="center", fontsize=12.5, color=MUTE)
ax.set_yticks(range(len(order))); ax.set_yticklabels(order, fontsize=14.5, color=INK)
ax.set_xlim(0, 21); ax.set_xticks([0, 5, 10, 15, 20]); ax.set_xticklabels(["0%", "5%", "10%", "15%", "20%"])
ax.set_ylim(-0.6, len(order) + 0.2)
ax.tick_params(axis="x", labelsize=12.5, colors=MUTE, length=0); ax.tick_params(axis="y", length=0, pad=10)
ax.grid(axis="x", color="#e6e6e6", lw=1); ax.set_axisbelow(True)
[s.set_visible(False) for s in ax.spines.values()]
fig.legend(handles=[Line2D([0], [0], marker="o", color="none", markerfacecolor="#fff", markeredgecolor="#888", markersize=12, markeredgewidth=2, label="2019 to 2021"),
                    Line2D([0], [0], marker="o", color="none", markerfacecolor=DOWN, markersize=12, label="2023 to 2025, lower"),
                    Line2D([0], [0], marker="o", color="none", markerfacecolor=UP, markersize=12, label="2023 to 2025, higher")],
           loc="upper left", bbox_to_anchor=(0.03, 0.855), ncol=3, frameon=False, fontsize=14)
fig.savefig(OUT + "essex-smoking-2019-21-2023-25-dots.png", facecolor=BG); plt.close(fig)

# ---- 3. Table: four measures, each area against England (OHID's own test)
COLS = [("smoke", "Adults who smoke", "%", "2023 to 2025"), ("inactive", "Inactive adults", "%", "Nov 2024 to Nov 2025"),
        ("overweight", "Overweight or obese", "%", "Nov 2024 to Nov 2025"), ("alcohol", "Alcohol hospital stays", "", "per 100,000, 2024/25")]
FILL = {"better": "#3f73b5", "similar": "#e4e4e0", "worse": "#d9822b"}
TXT = {"better": "#fff", "similar": INK, "worse": "#fff"}
score = lambda n: sum({"better": -1, "worse": 1}.get(A[n][k]["cmp"], 0) for k, *_ in COLS)
rows = sorted(A, key=lambda n: (score(n), n))
fig = frame("Brentwood beats England on all four measures. Thurrock is worse on three.",
            "Each area compared with England. Colour shows OHID's test: is the gap bigger than the margin of error?", size=(16, 13.2), src=SRC3)
ax = fig.add_axes([0.03, 0.1, 0.94, 0.74]); ax.set_facecolor(BG); ax.axis("off")
nr = len(rows) + 3; ax.set_xlim(0, 5); ax.set_ylim(nr, -0.2)
for j, (k, t, u, per) in enumerate(COLS):
    ax.text(1.5 + j * 0.88, 0.05, t, ha="center", va="center", fontsize=14.5, fontweight="bold", color=INK)
    ax.text(1.5 + j * 0.88, 0.55, per, ha="center", va="center", fontsize=11.5, color=MUTE)
def line(i, name, vals, bold=False):
    y = i + 1.5
    ax.text(0.02, y, name, ha="left", va="center", fontsize=15, color=INK, fontweight="bold" if bold else "normal")
    for j, (k, t, u, per) in enumerate(COLS):
        v = vals[k]; cmp = v.get("cmp", "") if not bold else ""
        ax.add_patch(FancyBboxPatch((1.5 + j * 0.88 - 0.4, y - 0.38), 0.8, 0.76, boxstyle="round,pad=0,rounding_size=0.06",
                                    facecolor=FILL.get(cmp, "#fff"), edgecolor="#d5d5d0" if bold else BG, lw=1.2))
        lab = f"{v['v']:.1f}%" if u == "%" else f"{v['v']:,.0f}"
        ax.text(1.5 + j * 0.88, y, lab, ha="center", va="center", fontsize=15, color=TXT.get(cmp, INK), fontweight="bold")
line(0, "England", G, bold=True)
for i, n in enumerate(rows): line(i + 1.25, n, A[n])
fig.legend(handles=[Patch(color=FILL["better"], label="Better than England"), Patch(color=FILL["similar"], label="No clear difference"),
                    Patch(color=FILL["worse"], label="Worse than England")], loc="lower left", bbox_to_anchor=(0.03, 0.05), ncol=3, frameon=False, fontsize=14)
fig.savefig(OUT + "essex-health-check-table-2027.png", facecolor=BG); plt.close(fig)

# hero pictures, 1200 x 655 (story and Weekend box) and 1200 x 630 (share card): the smoking map
for name, hgt in (("essex-health-check-2027-wide", 6.55), ("essex-health-check-2027-og", 6.3)):
    fig = plt.figure(figsize=(12, hgt), dpi=100); fig.patch.set_facecolor(BG)
    fig.text(0.045, 0.87, "How many adults", fontsize=30, fontweight="bold", color="#111")
    fig.text(0.045, 0.78, "smoke where you live?", fontsize=30, fontweight="bold", color="#111")
    fig.text(0.045, 0.70, "Share of adults who smoke,", fontsize=16, color="#555")
    fig.text(0.045, 0.655, "2023 to 2025", fontsize=16, color="#555")
    for i, b in enumerate(bins):
        y = 0.53 - i * 0.065
        fig.patches.append(plt.Rectangle((0.045, y), 0.03, 0.045, transform=fig.transFigure, color=SEQ[i]))
        fig.text(0.085, y + 0.008, b[2], fontsize=14, color=INK)
    fig.text(0.045, 0.035, "The Seax  ·  Source: OHID, ONS", fontsize=12, color="#888")
    ax = fig.add_axes([0.43, 0.03, 0.56, 0.94]); draw_map(ax, fs=9.5, small=8)
    fig.savefig("/tmp/" + name + ".png", facecolor=BG); plt.close(fig)
    Image.open("/tmp/" + name + ".png").convert("RGB").save("img/people/" + name + ".jpg", quality=90)
for f in ("essex-smoking-map-2023-25", "essex-smoking-2019-21-2023-25-dots", "essex-health-check-table-2027"):
    print(f, Image.open(OUT + f + ".png").size)
print("rows order", rows)
