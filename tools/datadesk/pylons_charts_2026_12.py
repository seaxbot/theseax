# Charts for the 6 Dec 2026 "Full Story" on the Norwich to Tilbury pylons (owner, 5 Dec 2026). Run from the repo root.
# Every figure is typed from a named primary document (see SOURCES in each chart); nothing is estimated.
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in fm.findSystemFonts():
    if "Inter" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Inter"
BG = "#fbfbf9"; INK = "#1a1a1a"; MUTE = "#666"; RED = "#c8102e"; BLUE = "#2b78d4"; GREY = "#b9b9b4"; GOLD = "#d79f2b"
OUT = "img/charts/"
def frame(title, sub, src, size=(16, 9)):
    fig = plt.figure(figsize=size, dpi=100); fig.patch.set_facecolor(BG)
    fig.text(0.035, 0.915, title, fontsize=30, fontweight="bold", color="#111")
    fig.text(0.035, 0.86, sub, fontsize=17, color="#555")
    fig.text(0.035, 0.035, src, fontsize=11.5, color="#888")
    return fig
def clean(ax):
    ax.set_facecolor(BG); [s.set_visible(False) for s in ax.spines.values()]

# 1. Timeline (vertical list, one row per milestone)
ev = [("2022", "First public consultation, as East Anglia GREEN", True),
      ("Summer 2023", "Second consultation closes (21 August)", True),
      ("July 2024", "Formal (statutory) consultation closes", True),
      ("29 Aug 2025", "Planning application submitted", True),
      ("Feb 2026", "Public examination hearings begin", True),
      ("10 Aug 2026", "Examination closes", True),
      ("10 Nov 2026", "Inspectors send their recommendation to the Government", True),
      ("8 Dec 2026", "Community fund consultation closes", False),
      ("By 10 Feb 2027", "Government decision due", False),
      ("2027 to 2031", "Building, if approved (National Grid's plan: about four years)", False)]
fig = frame("From first plans to a decision: the pylons timeline",
            "Key dates for the Norwich to Tilbury power line. Hollow circles are still to come",
            "Sources: National Grid; Planning Inspectorate; Suffolk County Council; Tendring District Council", size=(16, 10.5))
ax = fig.add_axes([0.05, 0.09, 0.9, 0.72]); clean(ax)
n = len(ev); ys = [n - 1 - i for i in range(n)]
ax.plot([0, 0], [ys[-1], ys[0]], color=GREY, lw=3, zorder=1)
ax.plot([0, 0], [ys[6], ys[0]], color=RED, lw=4, zorder=2)
for y, (d, lab, past) in zip(ys, ev):
    ax.scatter([0], [y], s=230, zorder=3, color=RED if past else BG, edgecolor=RED, linewidth=2.8)
    ax.text(0.35, y, d, va="center", fontsize=17, fontweight="bold", color=INK)
    ax.text(2.6, y, lab, va="center", fontsize=16, color="#333")
ax.text(0.35, (ys[6] + ys[7]) / 2, "We are here", va="center", fontsize=12.5, color=RED, fontweight="bold")
ax.set_xlim(-0.3, 12); ax.set_ylim(-0.6, n - 0.4); ax.set_xticks([]); ax.set_yticks([])
fig.savefig(OUT + "norwich-tilbury-pylons-timeline.png", facecolor=BG); plt.close(fig)

# 2. Generation: what is connected versus what has signed up to connect (MW, National Grid Statement of Reasons)
existing, total = 6552.4, 33472.3
fig = frame("Five times more power wants to connect in East Anglia",
            "Installed generation in the region today, and the total if every signed connection agreement goes ahead (gigawatts)",
            "Source: National Grid, Norwich to Tilbury Statement of Reasons (application documents, 2025). Export capability: NESO East Anglia Network Study, March 2024")
ax = fig.add_axes([0.25, 0.2, 0.68, 0.55]); clean(ax)
labels = ["Installed now\n(2025 figure)", "With all signed\nconnection agreements"]; vals = [existing / 1000, total / 1000]
ax.barh([1, 0], vals, height=0.5, color=[GREY, RED], zorder=3)
for yv, v in zip([1, 0], vals): ax.text(v + 0.5, yv, f"{v:.1f} GW", va="center", fontsize=17, fontweight="bold", color=INK)
ax.axvline(4.2, color=BLUE, lw=2, ls=(0, (4, 3)), zorder=4)
ax.text(4.5, 1.47, "The existing grid can export\nabout 4.2 GW out of the region", fontsize=12.5, color=BLUE, va="center")
ax.set_yticks([1, 0]); ax.set_yticklabels(labels, fontsize=16, color=INK); ax.tick_params(length=0)
ax.set_xlim(0, 40); ax.set_xticks([0, 10, 20, 30, 40]); ax.set_xticklabels(["0", "10", "20", "30", "40 GW"], fontsize=12.5, color=MUTE)
ax.grid(axis="x", color="#e6e6e6", lw=1); ax.set_axisbelow(True); ax.set_ylim(-0.5, 1.75)
fig.savefig(OUT + "norwich-tilbury-pylons-generation.png", facecolor=BG); plt.close(fig)

# 3. Route: overhead versus underground (km)
oh, ug = 159, 21
fig = frame("Almost nine-tenths of the line would be on pylons",
            "The planned 400,000-volt line, by length (kilometres, approximate)",
            "Source: National Grid application (August 2025); Colchester City Council Local Impact Report (2026). About 509 pylons in all", size=(16, 6))
ax = fig.add_axes([0.04, 0.22, 0.92, 0.36]); clean(ax)
ax.barh([0], [oh], color=RED, height=0.55, zorder=3); ax.barh([0], [ug], left=[oh + 0.8], color=BLUE, height=0.55, zorder=3)
ax.text(oh / 2, 0, f"Overhead on pylons: about {oh} km", ha="center", va="center", fontsize=18, fontweight="bold", color="white")
ax.text(oh + ug / 2, 0.52, f"Underground:\nabout {ug} km", ha="center", va="bottom", fontsize=14, fontweight="bold", color=BLUE)
ax.text(oh + ug / 2, -0.4, "mostly Dedham Vale", ha="center", va="top", fontsize=12, color=MUTE)
ax.set_xlim(0, oh + ug + 2); ax.set_ylim(-0.9, 1.25); ax.set_xticks([]); ax.set_yticks([])
fig.savefig(OUT + "norwich-tilbury-pylons-route-split.png", facecolor=BG); plt.close(fig)

# 4. Cost range of the options NESO assessed (capital cost, £bn)
fig = frame("The alternatives: £2.3bn to £6.4bn",
            "Capital cost of the cheapest and dearest options in the national electricity system operator's 2024 study",
            "Source: ESO (now NESO) East Anglia Network Study appendices, March 2024. Capital cost only", size=(16, 7))
ax = fig.add_axes([0.3, 0.2, 0.63, 0.52]); clean(ax)
lab = ["Cheapest: onshore route\nwithout the Tendring substation", "Dearest: mostly offshore\nroute (with the substation)"]; v = [2.3, 6.36]
ax.barh([1, 0], v, height=0.5, color=[BLUE, RED], zorder=3)
for yv, x in zip([1, 0], v): ax.text(x + 0.08, yv, f"£{x:.1f}bn", va="center", fontsize=17, fontweight="bold", color=INK)
ax.set_yticks([1, 0]); ax.set_yticklabels(lab, fontsize=15, color=INK); ax.tick_params(length=0)
ax.set_xlim(0, 7.5); ax.set_xticks([0, 2, 4, 6]); ax.set_xticklabels(["£0", "£2bn", "£4bn", "£6bn"], fontsize=12.5, color=MUTE)
ax.grid(axis="x", color="#e6e6e6", lw=1); ax.set_axisbelow(True); ax.set_ylim(-0.5, 1.5)
fig.savefig(OUT + "norwich-tilbury-pylons-option-costs.png", facecolor=BG); plt.close(fig)
print("ok")
