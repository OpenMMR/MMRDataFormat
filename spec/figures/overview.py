# Concept sketch: a measurement setup and what a measurement file keeps of it (chapter 1).
import numpy as np
from matplotlib.patches import Arc, Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle

from sketch import BLUE, GREEN, GREY, INK, ORANGE, PURPLE, arrow, canvas, save, text

fig, ax = canvas(16, 8.4)

# --- coil array: four flat coils on a plate, seen at an angle -------------------------------------
ax.add_patch(Polygon([(0.6, 1.4), (6.4, 1.4), (7.4, 2.9), (1.6, 2.9)], closed=True,
                     fc=BLUE + "18", ec=BLUE, lw=1.4))
for cx in (1.9, 3.3, 4.7, 6.1):
    for r in (0.55, 0.42, 0.29):
        ax.add_patch(Ellipse((cx, 2.15), 2 * r, 0.9 * r, fc="none", ec=BLUE, lw=1.1))
text(ax, 3.9, 0.95, "coils, chains: /setup", color=BLUE)

# --- sensor: sphere on a torsion fibre in a housing, ringing ---------------------------------------
sx, sy = 4.0, 5.5
ax.add_patch(FancyBboxPatch((sx - 0.75, sy - 0.75), 1.5, 1.6, boxstyle="round,pad=0.05,rounding_size=0.25",
                            fc=GREEN + "18", ec=GREEN, lw=1.4))
ax.plot([sx, sx], [sy + 0.85, sy + 0.25], color=GREEN, lw=1.0)
ax.add_patch(Circle((sx, sy), 0.25, fc=GREEN + "55", ec=GREEN, lw=1.3))
ax.add_patch(Arc((sx, sy - 0.05), 1.15, 0.5, theta1=195, theta2=330, ec=GREEN, lw=1.2))
arrow(ax, (sx + 0.5, sy - 0.19), (sx + 0.57, sy - 0.07), color=GREEN, lw=1.2)
text(ax, sx, sy + 1.25, "sensor: /scene", color=GREEN)

# --- excitation and ring-down -----------------------------------------------------------------------
arrow(ax, (2.6, 2.8), (sx - 0.8, sy - 0.6), color=ORANGE, rad=-0.25)
text(ax, 1.9, 4.6, "excite\n(/sequence, /tx)", color=ORANGE)
arrow(ax, (sx + 0.8, sy - 0.6), (5.4, 2.8), color=PURPLE, rad=-0.25)
t = np.linspace(0, 1, 200)
ax.plot(5.6 + 1.5 * t, 4.6 + 0.45 * np.exp(-3.2 * t) * np.sin(2 * np.pi * 7 * t), color=PURPLE, lw=1.1)
text(ax, 5.75, 3.75, "ring-down: /rx", ha="left", color=PURPLE)

# --- the measurement file ---------------------------------------------------------------------------
fx, fy, fw, fh = 8.9, 1.0, 4.4, 6.6
ax.add_patch(Polygon([(fx, fy), (fx + fw, fy), (fx + fw, fy + fh - 0.6), (fx + fw - 0.6, fy + fh),
                      (fx, fy + fh)], closed=True, fc="white", ec=INK, lw=1.4))
ax.plot([fx + fw - 0.6, fx + fw - 0.6, fx + fw], [fy + fh, fy + fh - 0.6, fy + fh - 0.6], color=INK, lw=1.1)
text(ax, fx + 0.3, fy + fh - 0.45, "run1.mmr", ha="left", fontsize=13, fontweight="bold")
rows = [("/setup", "coils, chains, timing", BLUE),
        ("/scene", "sensors", GREEN),
        ("/sequence", "planned", ORANGE),
        ("/tx", "commanded", ORANGE),
        ("/rx", "measured samples", PURPLE),
        ("/events, /aux", "what else happened", GREY)]
for i, (k, v, c) in enumerate(rows):
    y = fy + fh - 1.35 - 0.85 * i
    text(ax, fx + 0.3, y + 0.12, k, ha="left", color=c, fontweight="bold")
    text(ax, fx + 0.55, y - 0.27, v, ha="left", color=INK, fontsize=9.5)

arrow(ax, (7.6, 4.3), (fx - 0.15, 4.3), color=INK, lw=1.6)
text(ax, 8.2, 4.95, "written\nonce", fontsize=9)

# --- companion file ---------------------------------------------------------------------------------
px, py = 13.65, 1.0
ax.add_patch(Rectangle((px, py), 2.4, 3.4, fc=GREY + "12", ec=GREY, lw=1.3))
text(ax, px + 1.2, py + 2.8, "run1.\nprocessings.h5", fontsize=9, color=GREY)
text(ax, px + 1.2, py + 1.75, "tracking", fontsize=9, color=INK)
arrow(ax, (px + 1.2, py + 1.5), (px + 1.2, py + 0.95), color=INK, lw=1.1)
text(ax, px + 1.2, py + 0.65, "sensing", fontsize=9, color=INK)
arrow(ax, (fx + fw + 0.05, 5.6), (px + 1.2, py + 3.55), color=GREY, rad=-0.35, ls="--")
text(ax, 15.2, 5.9, "results,\nby id", fontsize=9.5, color=GREY)

save(fig, "overview")
