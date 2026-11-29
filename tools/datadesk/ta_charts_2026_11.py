# Charts for the 29 Nov 2026 temporary accommodation analysis. Run from the repo root after ta_recount_2026_11.py.
# Map and frame code reused from hygiene_charts_2026_11.py (ops/weekend.md).
import json, re, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Patch
from matplotlib.path import Path
from matplotlib import font_manager as fm
for f in fm.findSystemFonts():
    if "Inter" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Inter"
D = json.load(open("data/homelessness/essex-2026-06.json")); A = D["areas"]; T = D["essex12"]; R = D["regions"]
BG = "#fbfbf9"; INK = "#1a1a1a"; MUTE = "#666"; RED = "#c8102e"; GREY = "#d9d9d6"
SEQ = ["#fde8e4", "#f6bdb3", "#ea8a7c", "#d4513f", "#a11c22"]
SRC = "Source: The Seax analysis of MHCLG statutory homelessness tables for 30 June 2026 (published 26 November 2026), Open Government Licence"
OUT = "img/charts/"
NM = {"Southend-on-Sea": "Southend"}
def frame(title, sub, size=(16, 10.6)):
    fig = plt.figure(figsize=size, dpi=100); fig.patch.set_facecolor(BG)
    fig.text(0.035, 0.925, title, fontsize=30, fontweight="bold", color="#111")
    fig.text(0.035, 0.875, sub, fontsize=17, color="#555")
    fig.text(0.035, 0.03, SRC, fontsize=11.5, color="#888")
    return fig

# ---- 1. Map: households in temporary accommodation per 1,000 households
src = open("index.html", encoding="utf-8").read()
M = json.loads(re.search(r"^const ESSEX_MAP = (.*?);\s*$", src, re.M).group(1))
def path_of(d):
    verts, codes = [], []
    for cmd, xs, ys in re.findall(r"([MLZ])\s*(-?[\d.]+)?\s*(-?[\d.]+)?", d):
        if cmd == "Z": verts.append(verts[-1] if verts else (0, 0)); codes.append(Path.CLOSEPOLY)
        else: verts.append((float(xs), float(ys))); codes.append(Path.MOVETO if cmd == "M" else Path.LINETO)
    return Path(verts, codes)
bins = [(0, 2, "Under 2"), (2, 4, "2 to 3.9"), (4, 5.53, "4 to 5.5"), (5.53, 8, "5.6 to 7.9"), (8, 99, "8 or more")]
def colour(p):
    for i, (lo, hi, _) in enumerate(bins):
        if lo <= p < hi: return SEQ[i]
fig = frame("Where Essex's homeless households are", "Households in temporary accommodation for every 1,000 households in each council area, 30 June 2026. England: 5.5", size=(16, 13))
ax = fig.add_axes([0.03, 0.15, 0.94, 0.70]); ax.set_facecolor(BG)
cent = M.get("centroids", {})
for dn, d in M["districts"].items():
    a = A[dn]
    if a.get("missing"):
        ax.add_patch(PathPatch(path_of(d), facecolor="#ececea", edgecolor="#9a9a96", lw=1.2, hatch="///"))
        ax.add_patch(PathPatch(path_of(d), facecolor="none", edgecolor=BG, lw=2.2))
    else:
        ax.add_patch(PathPatch(path_of(d), facecolor=colour(a["rate26"]), edgecolor=BG, lw=2.2))
xs = []; ys = []
for dn, d in M["districts"].items():
    for x, y in re.findall(r"(-?[\d.]+)\s+(-?[\d.]+)", d): xs.append(float(x)); ys.append(float(y))
ax.set_xlim(min(xs) - 10, max(xs) + 10); ax.set_ylim(max(ys) + 10, min(ys) - 10); ax.set_aspect("equal"); ax.axis("off")
OFF = {"Southend-on-Sea": (14, 12), "Rochford": (10, -16), "Harlow": (0, -6), "Maldon": (-25, 52)}
for dn in M["districts"]:
    a = A[dn]; nm = NM.get(dn, dn); c = cent.get(dn)
    if not c: continue
    cx, cy = (c[0], c[1]) if isinstance(c, list) else (c["x"], c["y"])
    dx, dy = OFF.get(dn, (0, 0))
    lab = f"{nm}\nno figures" if a.get("missing") else f"{nm}\n{a['rate26']:.1f}"
    dark = (not a.get("missing")) and colour(a["rate26"]) in SEQ[3:]
    if dn in ("Harlow", "Southend-on-Sea"):   # too small to hold a label: put it outside with a leader line
        tx, ty = (cx - 62, cy - 62) if dn == "Harlow" else (cx + 92, cy + 34)
        ax.annotate(lab, xy=(cx, cy), xytext=(tx, ty), ha="center", va="center", fontsize=12.5, fontweight="bold", color=INK,
                    arrowprops=dict(arrowstyle="-", color="#555", lw=1.2), linespacing=1.15)
        continue
    if dn == "Castle Point":
        ax.annotate(lab, xy=(cx, cy), xytext=(cx + 70, cy + 58), ha="center", va="center", fontsize=12.5, fontweight="bold", color=INK,
                    arrowprops=dict(arrowstyle="-", color="#555", lw=1.2), linespacing=1.15)
        continue
    t = ax.text(cx + dx, cy + dy, lab, ha="center", va="center", fontsize=13 if nm not in ("Harlow", "Southend") else 11.5,
                fontweight="bold", color="#fff" if dark else INK, linespacing=1.15)
    if a.get("missing"): t.set_bbox(dict(facecolor="#ececea", edgecolor="none", pad=2.5))
fig.legend(handles=[Patch(color=SEQ[i], label=b[2]) for i, b in enumerate(bins)] + [Patch(facecolor="#ececea", edgecolor="#9a9a96", hatch="///", label="No figures published")],
           loc="lower left", bbox_to_anchor=(0.05, 0.06), ncol=6, frameon=False, fontsize=14, title="Households in temporary accommodation per 1,000 households", title_fontsize=14)
fig.savefig(OUT + "essex-temporary-accommodation-map-2026-06.png", facecolor=BG); plt.close(fig)

# ---- 2. Dumbbell: children, June 2025 to June 2026, by council
have = D["reporting"]
rows = sorted(((NM.get(n, n), A[n]["ch25"], A[n]["ch26"]) for n in have), key=lambda r: r[2])
fig = frame("Children in temporary accommodation, council by council", "Number of children on 30 June 2025 and on 30 June 2026. Basildon and Epping Forest have no published figures for 2026")
ax = fig.add_axes([0.15, 0.12, 0.78, 0.7]); ax.set_facecolor(BG)
for i, (n, b, a) in enumerate(rows):
    up = a >= b
    ax.plot([b, a], [i, i], color="#cfcfcf", lw=4, zorder=1, solid_capstyle="round")
    ax.scatter([b], [i], s=190, color="#9aa0a6", zorder=3, edgecolor=BG, linewidth=2)
    ax.scatter([a], [i], s=230, color=RED if up else "#1e6b45", zorder=4, edgecolor=BG, linewidth=2)
    ax.text(max(a, b) + 22, i, f"{a:,}  ({'+' if a - b >= 0 else '−'}{abs(a - b)})", va="center", fontsize=14, color=INK, fontweight="bold")
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=16)
ax.set_xlim(0, 1230); ax.set_xticks([0, 200, 400, 600, 800, 1000]); ax.set_xticklabels(["0", "200", "400", "600", "800", "1,000"], fontsize=13, color=MUTE)
ax.grid(axis="x", color="#e6e6e6", lw=1); ax.set_axisbelow(True)
[s.set_visible(False) for s in ax.spines.values()]; ax.tick_params(length=0, pad=10)
fig.legend(handles=[plt.Line2D([], [], marker="o", ls="", ms=13, color="#9aa0a6", label="30 June 2025"),
                    plt.Line2D([], [], marker="o", ls="", ms=14, color=RED, label="30 June 2026, higher"),
                    plt.Line2D([], [], marker="o", ls="", ms=14, color="#1e6b45", label="30 June 2026, lower")],
           loc="upper left", bbox_to_anchor=(0.03, 0.865), ncol=3, frameon=False, fontsize=14.5)
fig.savefig(OUT + "essex-temporary-accommodation-children-2025-2026.png", facecolor=BG); plt.close(fig)

# ---- 3. Bars: Essex rates against England
bars = [("North East", R["North East"]["rate"], 0), ("England outside London", R["Rest of England"]["rate"], 0), ("East of England", R["East of England"]["rate"], 0),
        ("South East", R["South East"]["rate"], 0), ("England", R["ENGLAND"]["rate"], 2)]
bars += [(NM.get(n, n), A[n]["rate26"], 1) for n in ("Southend-on-Sea", "Colchester", "Chelmsford", "Thurrock", "Harlow")]
bars += [("London", R["London"]["rate"], 0)]
bars.sort(key=lambda b: b[1])
fig = frame("Five Essex areas are above the England rate", "Households in temporary accommodation for every 1,000 households, 30 June 2026")
ax = fig.add_axes([0.24, 0.12, 0.70, 0.72]); ax.set_facecolor(BG)
for i, (n, v, k) in enumerate(bars):
    ax.barh(i, v, color=[("#b9bec4"), RED, "#1a1a1a"][k], height=0.68)
    ax.text(v + 0.25, i, f"{v:.1f}", va="center", fontsize=15, fontweight="bold", color=INK)
ax.set_yticks(range(len(bars))); ax.set_yticklabels([b[0] for b in bars], fontsize=16)
for lab, b in zip(ax.get_yticklabels(), bars):
    if b[2]: lab.set_fontweight("bold")
ax.set_xlim(0, 23.5); ax.set_xticks([0, 5, 10, 15, 20]); ax.set_xticklabels(["0", "5", "10", "15", "20"], fontsize=13, color=MUTE)
ax.grid(axis="x", color="#e6e6e6", lw=1); ax.set_axisbelow(True)
[s.set_visible(False) for s in ax.spines.values()]; ax.tick_params(length=0, pad=10)
fig.legend(handles=[Patch(color=RED, label="Essex council areas"), Patch(color="#1a1a1a", label="England"), Patch(color="#b9bec4", label="Regions")],
           loc="upper left", bbox_to_anchor=(0.03, 0.865), ncol=3, frameon=False, fontsize=14.5)
fig.savefig(OUT + "essex-temporary-accommodation-rates-england-2026-06.png", facecolor=BG); plt.close(fig)

# ---- 4. Ages: under 18s in temporary accommodation by single year of age, 12 councils
ages = T["ages"]
fig = frame("How old are they?", f"Under 18s in temporary accommodation in 12 Essex council areas by age, 30 June 2026. {T['under5']:,} of {T['u18']:,} are under five")
ax = fig.add_axes([0.07, 0.14, 0.88, 0.68]); ax.set_facecolor(BG)
for i, v in enumerate(ages):
    ax.bar(i, v, color=RED if i < 5 else "#e2a79f", width=0.78)
    ax.text(i, v + 5, str(v), ha="center", fontsize=13.5, fontweight="bold", color=INK)
ax.set_xticks(range(18)); ax.set_xticklabels(["Under 1"] + [str(i) for i in range(1, 18)], fontsize=14)
ax.set_ylim(0, max(ages) * 1.15); ax.set_yticks([0, 100, 200]); ax.set_yticklabels(["0", "100", "200"], fontsize=13, color=MUTE)
ax.grid(axis="y", color="#e6e6e6", lw=1); ax.set_axisbelow(True)
[s.set_visible(False) for s in ax.spines.values()]; ax.tick_params(length=0, pad=8)
ax.set_xlabel("Age in years", fontsize=14, color=MUTE, labelpad=10)
fig.legend(handles=[Patch(color=RED, label="Under five"), Patch(color="#e2a79f", label="Five to 17")], loc="upper left", bbox_to_anchor=(0.03, 0.865), ncol=2, frameon=False, fontsize=14.5)
fig.savefig(OUT + "essex-temporary-accommodation-ages-2026-06.png", facecolor=BG); plt.close(fig)
print("charts done")
