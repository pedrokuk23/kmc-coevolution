"""Flowchart: applying KMC (headroom procedure, Table 6, inside the calibration loop, Table 11)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 6.6, "savefig.dpi": 300})
W, H = 106, 140
fig = plt.figure(figsize=(3.3, 3.3 * H / W))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")

def box(x, y, w, h, t, fc="#F4F4F2", ec="#6B6B6B", bold=False, tc="black", fs=None):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=1.5",
                                fc=fc, ec=ec, lw=0.7))
    ax.text(x, y, t, ha="center", va="center", fontweight="bold" if bold else "normal", color=tc, linespacing=1.25, fontsize=fs)

def dia(x, y, w, h, t):
    ax.add_patch(Polygon([(x - w / 2, y), (x, y + h / 2), (x + w / 2, y), (x, y - h / 2)], closed=True,
                         fc="#FFF3E6", ec="#C8572A", lw=0.8))
    ax.text(x, y, t, ha="center", va="center", linespacing=1.2)

def arr(pts, dashed=False, color="#333333"):
    for (x0, y0), (x1, y1) in zip(pts[:-2], pts[1:-1]):
        ax.plot([x0, x1], [y0, y1], color=color, lw=0.7, ls="--" if dashed else "-")
    ax.annotate("", xy=pts[-1], xytext=pts[-2],
                arrowprops=dict(arrowstyle="-|>", lw=0.7, color=color, ls="--" if dashed else "-",
                                shrinkA=0, shrinkB=0, mutation_scale=6))

def lab(x, y, t, ha="left"):
    ax.text(x, y, t, ha=ha, va="center", style="italic", color="#444444", fontsize=6.2)

# nodes (Table 6 order: step 0 screen, step 2 fit, step 6 acceptance, steps 3/3b, step 4, step 5)
box(50, 135, 70, 7, "Priors from public data (Table 11, step 2)", fc="#ECECEC")
box(50, 124, 80, 9, "Define claim, target region $X_f$, and cost,\nschedule, and exposure limits")
box(50, 113, 80, 7, "Assess $K$, $M$, and cumulative cost (Table 11, step 1)")
box(50, 102.5, 80, 9, "Fit (8)–(10); update $\\bar{K}$, $\\bar{M}$, $K_{need}$\n(Table 6, step 2; Table 11, steps 3–4)")
box(50, 92, 80, 8, "Keep admissible activities (step 0); if data coverage\ndoes not track $M$, use the model with $D$ (step 0a)")
dia(50, 79, 30, 12, "$x \\in X_f$?")
box(85.6, 79, 28.5, 10, "Outside review of\nthe record (step 6)", fc="#DDE5EF", ec="#1F3A5F", fs=5.4)
dia(85.6, 65, 25, 11, "Target +\nmargin met?")
box(61.5, 65, 17, 9, "Accept:\ncheckpoint", fc="#1F3A5F", ec="#1F3A5F", tc="white")
box(85.6, 52.5, 27.2, 7, "Reading joins the\nfit (re-fit, step 2)", fc="#E8EDF4", ec="#1F3A5F", fs=6.0)
dia(85.6, 41.5, 24, 10, "Still in $X_f$?")
box(85.6, 29.5, 27.2, 8, "T if admissible,\nelse best S or E", fc="#E8EDF4", ec="#1F3A5F", fs=6.0)
dia(50, 50, 36, 14, "$M < M_{req}$ and\n$K \\geq K_{need}$?")
dia(16, 50, 28, 12, "Hazard\nwithin limit?")
box(16, 67.5, 27, 15, "Reduce exposure,\nbuild K to $K_{test}$,\nor re-approve\nlimit (3b)", fc="#F4F4F2", fs=6.2)
box(16, 33, 26, 8, "Integrated\ntest T (step 3)", fc="#F7E1D3", ec="#C8572A")
box(50, 32, 28, 11, "Best admissible\nS, E, or T, net of\nshock (step 4)", fc="#DCE8F3", ec="#1D5B8F")
box(50, 17, 80, 8, "Execute; record result, cost, and any shock")
box(50, 5, 80, 8, "Track coefficients across projects (Table 11, step 6)", fc="#ECECEC")

# arrows
arr([(50, 131.5), (50, 128.5)]); arr([(50, 119.5), (50, 116.5)]); arr([(50, 109.5), (50, 107)]); arr([(50, 98), (50, 96)])
arr([(50, 88), (50, 85)])
arr([(65, 79), (72, 79)]); lab(66, 81.3, "yes")
arr([(85.6, 74), (85.6, 70.5)])
arr([(73.1, 65), (70, 65)]); lab(70.6, 67.2, "yes")
arr([(85.6, 59.5), (85.6, 56)]); lab(86.8, 57.9, "no")
arr([(85.6, 49), (85.6, 46.5)])
arr([(85.6, 36.5), (85.6, 33.5)]); lab(86.8, 35.0, "yes")
arr([(85.6, 25.5), (85.6, 21)])
arr([(73.6, 41.5), (70.5, 41.5), (70.5, 50), (68, 50)]); lab(71.0, 39.6, "no")
arr([(50, 73), (50, 57)]); lab(51.5, 71, "no")
arr([(32, 50), (30, 50)]); lab(30.5, 52.5, "yes")
arr([(50, 43), (50, 37.5)]); lab(51.5, 40.6, "no")
arr([(16, 44), (16, 37)]); lab(17.5, 40.5, "yes")
arr([(16, 56), (16, 60)]); lab(17.5, 58.0, "no")
arr([(16, 75), (16, 88)])
arr([(16, 29), (16, 21)])
arr([(50, 26.5), (50, 21)])
# loop back to assessment
arr([(90, 17), (100, 17), (100, 113), (90, 113)], color="#C8572A")
ax.text(102.2, 63, "reassess after each result or saturation (step 5)",
        rotation=90, ha="left", va="center", color="#C8572A", fontsize=6.2)
arr([(50, 13), (50, 9)], dashed=True, color="#777777")

fig.savefig("../figures/Fig8.png"); fig.savefig("../figures/Fig8.pdf"); plt.close(fig)
