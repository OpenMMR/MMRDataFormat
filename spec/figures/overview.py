# Concept sketch: a measurement setup and what a measurement file keeps of it (chapter 1).
import numpy as np
from matplotlib.patches import Polygon, Wedge

from sketch import (BLUE, GREEN, GREY, INK, ORANGE, PURPLE, RED, canvas, chevron, fill, hatch, save, stroke,
                    text)

fig, ax = canvas(16, 7.6)


def curve(p, q, bend, color, lw=1.7):
    """A bent arrow from p to q; bend shifts the middle sideways."""
    p, q = np.array(p), np.array(q)
    n = np.array([-(q - p)[1], (q - p)[0]]) / np.hypot(*(q - p))
    t = np.linspace(0, 1, 60)[:, None]
    pts = (1 - t) * p + t * q + bend * 4 * t * (1 - t) * n
    stroke(ax, pts[:, 0], pts[:, 1], color=color, lw=lw)
    chevron(ax, pts[:, 0], pts[:, 1], size=0.2, color=color, lw=lw)


def document(x, y, w, h, fold=0.55, fc="white", ec=INK):
    pts = [(x, y), (x + w, y), (x + w, y + h - fold), (x + w - fold, y + h), (x, y + h), (x, y)]
    fill(ax, Polygon(pts, closed=True, fc=fc))
    stroke(ax, *zip(*pts), color=ec, lw=1.8)
    stroke(ax, [x + w - fold, x + w - fold, x + w], [y + h, y + h - fold, y + h - fold], color=ec, lw=1.3)


# --- coil array: four flat coils on a plate, seen at an angle -----------------------------------------
plate = [(0.4, 1.2), (6.0, 1.2), (6.9, 2.6), (1.3, 2.6), (0.4, 1.2)]
fill(ax, Polygon(plate, closed=True, fc=BLUE + "18"))
stroke(ax, *zip(*plate), color=BLUE, lw=1.8)
t = np.linspace(0, 2 * np.pi, 80)
for cx in (1.75, 3.05, 4.35, 5.65):
    for r in (0.5, 0.36, 0.22):
        stroke(ax, cx + r * np.cos(t), 1.9 + 0.42 * r * np.sin(t), color=BLUE, lw=1.3)
text(ax, 3.65, 0.6, "coils, chains: /setup", color=BLUE)

# --- sensor: magnetized sphere on a fibre ------------------------------------------------------------
c, r = np.array([3.65, 5.0]), 0.55
hatch(ax, 3.1, 4.2, 6.55, 6.75, 5)
stroke(ax, [c[0], c[0]], [c[1] + r, 6.55])
fill(ax, Wedge(c, r, 10, 190, fc=RED + "cc"))
fill(ax, Wedge(c, r, 190, 370, fc=BLUE + "cc"))
th = np.linspace(0, 2 * np.pi, 120)
stroke(ax, c[0] + r * np.cos(th), c[1] + r * np.sin(th))
text(ax, 2.85, 5.0, "sensor: /scene", color=GREEN, ha="right")

# --- excitation and ring-down ------------------------------------------------------------------------
curve((2.65, 2.55), (3.3, 4.45), 0.25, ORANGE)
text(ax, 1.0, 3.9, "excite", color=ORANGE)
text(ax, 1.0, 3.45, "/sequence, /tx", color=ORANGE, fontsize=10)
for k, rr in enumerate((0.85, 1.15)):                                   # the field it radiates
    a = np.radians(np.linspace(-45, 15, 40))
    stroke(ax, c[0] + rr * np.cos(a), c[1] + rr * np.sin(a), color=PURPLE, lw=2.0 - 0.6 * k, alpha=1 - 0.35 * k)
curve((4.35, 4.3), (5.0, 2.55), 0.3, PURPLE)
text(ax, 5.3, 3.75, "ring-down", ha="left", color=PURPLE)
text(ax, 5.3, 3.3, "/rx", ha="left", color=PURPLE, fontsize=10)

# --- the measurement file ----------------------------------------------------------------------------
fx, fy, fw, fh = 7.6, 0.5, 4.4, 6.6
document(fx, fy, fw, fh)
text(ax, fx + 0.3, fy + fh - 0.45, "run1.mmr", ha="left", fontsize=13, fontweight="bold")
rows = [("/setup", "coils, chains, timing", BLUE),
        ("/scene", "sensors", GREEN),
        ("/sequence", "planned", ORANGE),
        ("/tx", "commanded", ORANGE),
        ("/rx", "measured samples", PURPLE),
        ("/events, /aux", "what else happened", GREY)]
for i, (k, v, col) in enumerate(rows):
    y = fy + fh - 1.35 - 0.88 * i
    text(ax, fx + 0.3, y + 0.14, k, ha="left", color=col, fontweight="bold")
    text(ax, fx + 0.5, y - 0.28, v, ha="left", fontsize=9.5)
curve((6.3, 5.0), (7.4, 5.0), 0.0, INK)
text(ax, 6.85, 5.95, "written", fontsize=9.5)
text(ax, 6.85, 5.55, "once", fontsize=9.5)

# --- companion file ----------------------------------------------------------------------------------
px, py, pw, ph = 12.75, 0.5, 3.15, 3.9
document(px, py, pw, ph, fold=0.45, fc=GREY + "14", ec=GREY)
text(ax, px + 0.25, py + ph - 0.45, "run1.", ha="left", fontsize=10, color=GREY, fontweight="bold")
text(ax, px + 0.25, py + ph - 0.9, "processings.h5", ha="left", fontsize=9.5, color=GREY, fontweight="bold")
text(ax, px + pw / 2, py + 1.95, "tracking", fontsize=10)
curve((px + pw / 2, py + 1.65), (px + pw / 2, py + 1.05), 0.0, INK, lw=1.3)
text(ax, px + pw / 2, py + 0.7, "sensing", fontsize=10)
curve((fx + fw + 0.15, 5.7), (px + pw / 2, py + ph + 0.2), 0.25, GREY)
text(ax, 14.3, 6.75, "results, they name", fontsize=10, color=GREY)
text(ax, 14.3, 6.3, "the measurement id", fontsize=10, color=GREY)

save(fig, "overview")
