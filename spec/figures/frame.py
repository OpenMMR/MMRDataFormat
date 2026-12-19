# One frame of the example measurement: its segments, what is sent and received, and the time of a sample
# (chapter 3).
import numpy as np
from matplotlib.patches import Rectangle

from sketch import GREY, INK, ORANGE, PURPLE, arrow, canvas, save, text

fig, ax = canvas(16, 7.6)

x0, x1, x2, x3 = 1.6, 4.8, 6.4, 14.6          # frame start, segment boundaries, frame end (not to scale)
ytx, yrx, yax = 4.6, 2.85, 1.55

# segments
for (a, b, title, sub) in [(x0, x1, "segment 0", "transmit, 500"), (x1, x2, "seg. 1", "pause, 50"),
                           (x2, x3, "segment 2", "record, 2000 samples")]:
    ax.add_patch(Rectangle((a, 5.6), b - a, 1.2, fc=GREY + "10", ec=GREY, lw=1.2))
    text(ax, (a + b) / 2, 6.45, title, fontsize=10 if b - a > 2 else 9, color=GREY)
    text(ax, (a + b) / 2, 5.95, sub, fontsize=9 if b - a > 2 else 8.5, color=INK)
    ax.plot([a, a], [0.9, 5.6], color=GREY, lw=0.8, ls=":")
ax.plot([x3, x3], [0.9, 5.6], color=GREY, lw=0.8, ls=":")

# transmit row
text(ax, 0.75, ytx, "/tx", color=ORANGE, fontweight="bold")
t = np.linspace(0, 1, 300)
ax.plot(x0 + (x1 - x0) * t, ytx + 0.5 * np.sin(2 * np.pi * 3.5 * t), color=ORANGE, lw=1.3)
ax.plot([x1, x3], [ytx, ytx], color=ORANGE, lw=1.1)
text(ax, 10.3, ytx + 0.35, "tone 113 Hz, 0.3 A in segment 0, nothing after", fontsize=9, color=ORANGE)

# receive row
text(ax, 0.75, yrx, "/rx", color=PURPLE, fontweight="bold")
ax.plot([x0, x2], [yrx, yrx], color=GREY, lw=1.0, ls="--")
text(ax, (x0 + x2) / 2, yrx + 0.35, "receiver off, not stored", fontsize=9, color=GREY)
t = np.linspace(0, 1, 500)
ax.plot(x2 + (x3 - x2) * t, yrx + 0.55 * np.exp(-2.5 * t) * np.sin(2 * np.pi * 14 * t), color=PURPLE, lw=1.1)
text(ax, 12.0, yrx + 0.85, "stored in /rx/data/f", fontsize=9, color=PURPLE)

# time axis with the sample of interest
arrow(ax, (x0 - 0.4, yax), (15.6, yax), color=INK, lw=1.2)
text(ax, 15.6, yax - 0.35, "t", fontsize=10)
xk = 9.3
for x, lab in [(x0, "start_s"), (x2, "t0")]:
    ax.plot([x, x], [yax - 0.15, yax + 0.15], color=INK, lw=1.2)
    text(ax, x, yax - 0.45, lab, fontsize=9.5)
ax.plot([xk, xk], [yax - 0.15, yrx + 0.6], color=PURPLE, lw=1.0, ls="--")
text(ax, xk, yax - 0.45, "sample k", fontsize=9.5, color=PURPLE)
arrow(ax, (x0, yax + 0.35), (x2, yax + 0.35), style="<|-|>", lw=1.0, color=GREY)
text(ax, (x0 + x2) / 2, yax + 0.7, "550 samples", fontsize=9, color=GREY)
text(ax, 8.6, 0.45, "time of sample k  =  start_s + (550 + k) / 50 kHz", fontsize=10.5)

save(fig, "frame")
