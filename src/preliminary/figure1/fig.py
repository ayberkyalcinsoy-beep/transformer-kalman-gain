"""Trajectory figure (one example run) for the slide (Turkish) and the proposal PDF (English).
Usage: python3 fig.py <tr|en> <out.png> <width_in> <height_in> <dpi> <base_fontsize_pt> [background]
"""
import sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

lang, out = sys.argv[1], sys.argv[2]
W, H, dpi, fs = float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6])
bg = sys.argv[7] if len(sys.argv) > 7 else "#F7F7F3"
font = sys.argv[8] if len(sys.argv) > 8 else "Inter"

L = {
    "tr": dict(truth="Gerçek rota", meas="Radar ölçümleri", low="Kalman, düşük q", high="Kalman, yüksek q",
               x="Doğu (km)", y="Kuzey (km)"),
    "en": dict(truth="True path", meas="Radar measurements", low="Kalman filter, low $q$", high="Kalman filter, high $q$",
               x="East (km)", y="North (km)"),
}[lang]

INK, MUTED, GRID = "#13233A", "#5B6675", "#E3E6EA"
DOTS, LOW, HIGH = "#9AA3AE", "#D9772B", "#2A63C4"

d = json.load(open("holding_points.json"))
arr = lambda k: np.array([[p["x"], p["y"]] for p in d[k]])
truth, meas, low, high = arr("truth"), arr("meas"), arr("kf_low"), arr("kf_high")

plt.rcParams.update({"mathtext.fontset": "custom", "mathtext.rm": font, "mathtext.it": font + ":italic"})
plt.rcParams.update({"font.family": font, "font.size": fs, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#B8BFC8"})
fig, ax = plt.subplots(figsize=(W, H), dpi=dpi)
fig.patch.set_facecolor(bg)
ax.set_facecolor(bg)
k = fs / 16.0
ax.scatter(meas[:, 0], meas[:, 1], s=22 * k * k, color=DOTS, lw=0, zorder=1)
ax.plot(truth[:, 0], truth[:, 1], color=INK, lw=3.0 * k, zorder=3, solid_capstyle="round")
ax.plot(high[:, 0], high[:, 1], color=HIGH, lw=2.0 * k, zorder=4)
ax.plot(low[:, 0], low[:, 1], color=LOW, lw=3.0 * k, zorder=5)
ax.set_xlim(3.6, 10.4)
ax.set_ylim(-0.9, 5.6)
ax.set_aspect("equal", adjustable="datalim")
ax.set_xticks([4, 6, 8, 10])
ax.set_yticks([0, 2, 4])
ax.grid(color=GRID, lw=0.9 * k)
ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.tick_params(length=0, pad=6 * k)
ax.set_xlabel(L["x"])
ax.set_ylabel(L["y"])
handles = [Line2D([], [], color=INK, lw=3.0 * k),
           Line2D([], [], color=DOTS, marker="o", lw=0, markersize=6 * k),
           Line2D([], [], color=LOW, lw=3.0 * k),
           Line2D([], [], color=HIGH, lw=2.0 * k)]
labels = [L["truth"], L["meas"], L["low"], L["high"]]
ax.legend(handles, labels, loc="center left", bbox_to_anchor=(0.03, 0.47), frameon=False,
          handlelength=1.8, labelspacing=0.6, labelcolor=INK)
fig.tight_layout(pad=0.3)
fig.savefig(out, dpi=dpi, facecolor=bg)
print("saved", out, (fig.get_size_inches() * dpi).astype(int), "xlim", np.round(ax.get_xlim(), 2), "ylim", np.round(ax.get_ylim(), 2))
