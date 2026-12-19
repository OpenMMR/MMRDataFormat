# Profile magnetoelastic (chapter 4.5): a coated strip with a bias magnet above it, side view, and the
# displacement along the strip in its first two longitudinal harmonics.
import numpy as np
from matplotlib.patches import Rectangle

from sketch import GREEN, GREY, PURPLE, canvas, chevron, fill, magnet, save, stroke, text

fig, ax = canvas(16, 6.0)


def label(x, y, title, sub, ha="left"):
    text(ax, x, y + 0.2, title, fontsize=10.5, ha=ha, fontweight="bold")
    text(ax, x, y - 0.22, sub, fontsize=9.5, ha=ha, color=GREY)


x0, x1, ys = 1.0, 9.0, 3.4                                         # strip, side view (thickness exaggerated)
magnet(ax, (x0 + x1) / 2, ys + 1.0, x1 - x0, 0.28)                   # bias magnet, a thin strip above
fill(ax, Rectangle((x0, ys - 0.08), x1 - x0, 0.16, fc=GREY + "44"))
stroke(ax, [x0, x1, x1, x0, x0], [ys - 0.08, ys - 0.08, ys + 0.08, ys + 0.08, ys - 0.08], lw=1.6)
stroke(ax, [x0 + 0.05, x1 - 0.05], [ys + 0.16, ys + 0.16], color=GREEN, lw=2.4)   # coating
for xe, s in [(x0, -1), (x1, 1)]:                                  # the ends move apart and together
    xs = np.linspace(xe + 0.15 * s, xe + 0.85 * s, 20)
    stroke(ax, xs, np.full_like(xs, ys), lw=1.5)
    chevron(ax, xs, np.full_like(xs, ys), size=0.16, lw=1.5)
stroke(ax, [(x0 + x1) / 2] * 2, [ys - 0.35, ys + 0.35], color=GREY, lw=1.0, ls=(0, (2, 2)))
text(ax, (x0 + x1) / 2, ys - 0.6, "node", fontsize=9.5, color=GREY)

# displacement along the strip, fundamental and second harmonic
yb, h = 1.1, 0.65
stroke(ax, [x0, x1], [yb, yb], color=GREY, lw=1.0)
s = np.linspace(0, 1, 120)
stroke(ax, x0 + (x1 - x0) * s, yb - h * np.cos(np.pi * s), color=PURPLE, lw=1.8)
stroke(ax, x0 + (x1 - x0) * s, yb - 0.6 * h * np.cos(2 * np.pi * s), color=PURPLE, lw=1.1, ls=(0, (3, 3)))
text(ax, x0, yb - h - 0.45, "displacement along the strip: harmonic 1, harmonic 2 (dashed)", fontsize=9.5,
     color=PURPLE, ha="left")

for y, title, sub, target in [(5.1, "fixed/bias", "magnet strip 1 mm above (cuboid)", (9.15, ys + 1.0)),
                              (3.9, "strips/s1", "length, width, thickness, material", (9.9, ys)),
                              (2.7, "coating", "free form, part of strips/s1", (8.6, ys + 0.18)),
                              (1.5, "modeShapes", "strip, harmonic and scale per mode", (9.1, yb))]:
    label(11.0, y, title, sub)
    stroke(ax, [10.9, target[0]], [y, target[1]], color=GREY, lw=1.0)

save(fig, "profile-magnetoelastic")
