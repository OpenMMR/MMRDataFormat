# Profile lc (chapter 4.4): an LCQ sensor (coil on a ferrite core, capacitor, quartz in series) and the
# Butterworth-Van Dyke equivalent circuit that describes the quartz.
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

from sketch import GREY, canvas, fill, save, stroke, text

fig, ax = canvas(16, 6.0)
plt.rcParams.update({"mathtext.fontset": "custom", "mathtext.rm": "Kalam", "mathtext.it": "Kalam", "mathtext.cal": "Kalam"})


def label(x, y, title, sub, ha="left"):
    text(ax, x, y + 0.2, title, fontsize=10.5, ha=ha, fontweight="bold")
    text(ax, x, y - 0.22, sub, fontsize=9.5, ha=ha, color=GREY)


def capacitor(x, y, vertical=False, gap=0.2, half=0.35):
    """Two plates across a wire at (x, y); the wire runs horizontally unless vertical."""
    for s in (-gap / 2, gap / 2):
        if vertical:
            stroke(ax, [x - half, x + half], [y + s, y + s], lw=2.2)
        else:
            stroke(ax, [x + s, x + s], [y - half, y + half], lw=2.2)


def quartz(x, y):
    capacitor(x, y, gap=0.56, half=0.32)
    stroke(ax, [x - 0.14, x + 0.14, x + 0.14, x - 0.14, x - 0.14], [y - 0.4, y - 0.4, y + 0.4, y + 0.4, y - 0.4],
           lw=1.6)


def inductor(x0, x1, y, n=4, h=0.3):
    t = np.linspace(0, 1, 200)
    stroke(ax, x0 + (x1 - x0) * t, y + h * np.abs(np.sin(np.pi * n * t)), lw=1.6)


def resistor(x0, x1, y, n=6, h=0.2):
    xs = np.linspace(x0, x1, 2 * n + 1)
    ys = [y] + [y + (h if k % 2 else -h) for k in range(1, 2 * n)] + [y]
    stroke(ax, xs, ys, lw=1.6)


# --- the sensor: coil on a ferrite core, capacitor and quartz in one loop -----------------------------
yc, top = 1.6, 4.5
fill(ax, Rectangle((0.7, yc - 0.28), 4.0, 0.56, fc=GREY + "55"))            # ferrite core
stroke(ax, [0.7, 4.7, 4.7, 0.7, 0.7], [yc - 0.28, yc - 0.28, yc + 0.28, yc + 0.28, yc - 0.28], lw=1.3,
       color=GREY)
u = np.linspace(0, 7 * 2 * np.pi, 700)
stroke(ax, 1.2 + 3.0 * u / u[-1] + 0.14 * np.sin(u), yc + 0.5 * np.cos(u), lw=1.6)
stroke(ax, [1.2, 0.3, 0.3, 1.9], [yc + 0.5, yc + 0.5, top, top], lw=1.6)
stroke(ax, [2.3, 3.31], [top, top], lw=1.6)
stroke(ax, [3.87, 5.1, 5.1, 4.2], [top, top, yc + 0.5, yc + 0.5], lw=1.6)
capacitor(2.1, top, gap=0.4)
quartz(3.59, top)
label(5.6, 1.6, "coil", "outline, winding, core")
label(0.3, 0.45, "circuit", "L, C, R of the whole loop")
label(5.6, 4.5, "elements/q1", "quartz, in series")

# --- Butterworth-Van Dyke equivalent circuit of the quartz --------------------------------------------
xa, xb, y1, y2 = 9.4, 15.4, 3.9, 2.0
for x in (xa, xb):
    stroke(ax, [x, x], [y2, y1], lw=1.6)
    stroke(ax, [x - 0.5, x], [(y1 + y2) / 2, (y1 + y2) / 2], lw=1.6) if x == xa else \
        stroke(ax, [x, x + 0.5], [(y1 + y2) / 2, (y1 + y2) / 2], lw=1.6)
stroke(ax, [xa, 10.0], [y1, y1], lw=1.6)
resistor(10.0, 11.3, y1)
stroke(ax, [11.3, 11.6], [y1, y1], lw=1.6)
inductor(11.6, 13.0, y1)
stroke(ax, [13.0, 13.85], [y1, y1], lw=1.6)
capacitor(14.05, y1, gap=0.4)
stroke(ax, [14.25, xb], [y1, y1], lw=1.6)
stroke(ax, [xa, 12.2], [y2, y2], lw=1.6)
capacitor(12.4, y2, gap=0.4)
stroke(ax, [12.6, xb], [y2, y2], lw=1.6)
for x, s in [(10.65, r"$R_m$"), (12.3, r"$L_m$"), (14.05, r"$C_m$")]:
    text(ax, x, y1 + 0.7, s, fontsize=11)
text(ax, 12.4, y2 - 0.7, r"$C_0$", fontsize=11)
text(ax, 12.4, 5.5, "the quartz as Butterworth–Van Dyke circuit", fontsize=10.5, fontweight="bold")
text(ax, 12.4, 5.08, "motional branch parallel to the shunt capacitance", fontsize=9.5, color=GREY)

save(fig, "profile-lc")
