# Picture of the home page: the sensors the format describes, each ringing and radiating. Top: a torsional MMR
# (sphere on a fibre) and a cantilever MMR (magnet at the tip of a beam); bottom: an LC circuit and a
# magnetoelastic strip on its bias magnet. Writes docs/public/hero.svg.
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Arc, Polygon, Rectangle, Wedge

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "spec" / "figures"))
from sketch import BLUE, GREY, INK, PURPLE, RED, canvas, chevron, fill, stroke, text  # noqa: E402

fig, ax = canvas(10, 8.6)


def waves(c, r0, a0, a1, n=2, step=0.32):
    """Arcs of the radiated field around c, from radius r0 outwards, fading."""
    for i in range(n):
        ax.add_patch(Arc(c, 2 * (r0 + i * step), 2 * (r0 + i * step), theta1=a0, theta2=a1, ec=PURPLE,
                         lw=2.2 - 0.6 * i, alpha=1 - 0.35 * i, capstyle="round"))


def hatch(x0, x1, y0, y1, n, horizontal=True):
    """A clamp or ceiling: a line with short slanted ticks behind it."""
    if horizontal:
        stroke(ax, [x0, x1], [y0, y0], lw=1.8)
        for x in np.linspace(x0 + 0.1, x1 - 0.1, n):
            stroke(ax, [x, x + 0.18], [y0, y1], lw=1.1, color=GREY)
    else:
        stroke(ax, [x0, x0], [y0, y1], lw=1.8)
        for y in np.linspace(y0 + 0.1, y1 - 0.1, n):
            stroke(ax, [x0, x1], [y, y + 0.18], lw=1.1, color=GREY)


def magnet(x, y, w, h, angle=0.0):
    """A bar magnet, north red and south blue, centred at (x, y)."""
    ca, sa = np.cos(angle), np.sin(angle)
    rot = lambda px, py: (x + ca * px - sa * py, y + sa * px + ca * py)
    for (a, b, col) in [(-w / 2, 0, BLUE), (0, w / 2, RED)]:
        fill(ax, Polygon([rot(a, -h / 2), rot(b, -h / 2), rot(b, h / 2), rot(a, h / 2)], closed=True,
                         fc=col + "cc"))
    xs = [-w / 2, w / 2, w / 2, -w / 2, -w / 2]
    ys = [-h / 2, -h / 2, h / 2, h / 2, -h / 2]
    px, py = zip(*[rot(a, b) for a, b in zip(xs, ys)])
    stroke(ax, px, py, lw=1.8)


# --- torsional MMR: sphere on a fibre -----------------------------------------------------------------
c, r = np.array([2.2, 5.6]), 0.75
hatch(1.55, 2.85, 7.75, 7.98, 6)
fill(ax, Wedge(c, r, 20, 200, fc=RED + "cc"))
fill(ax, Wedge(c, r, 200, 380, fc=BLUE + "cc"))
th = np.radians(np.linspace(195, 333, 100))
ex, ey = c[0] + 1.6 * r * np.cos(th), c[1] - 0.1 + 0.42 * r * np.sin(th)
cross = np.arctan2(ey - c[1], ex - c[0])[np.argmin(np.abs(np.hypot(ex - c[0], ey - c[1]) - r))]
t = np.linspace(cross, cross + 2 * np.pi, 240)
stroke(ax, c[0] + r * np.cos(t), c[1] + r * np.sin(t))
stroke(ax, [c[0], c[0] + 0.01], [c[1] + r, 7.75])
stroke(ax, ex, ey, lw=1.7)
chevron(ax, ex, ey, size=0.2)
waves(c, 1.35, 5, 55)

# --- cantilever MMR: beam clamped on the left, magnet at its tip ---------------------------------------
x0, x1, yb = 5.6, 8.4, 6.2
hatch(x0, x0 - 0.25, 5.5, 6.9, 5, horizontal=False)
s = np.linspace(0, 1, 60)
for amp, kw in [(0.45, dict(color=GREY, lw=1.1, ls=(0, (3, 3)))), (-0.45, dict(color=GREY, lw=1.1, ls=(0, (3, 3)))),
                (0.0, {})]:
    stroke(ax, x0 + (x1 - x0) * s, yb + amp * s ** 2, **kw)
magnet(x1 + 0.22, yb, 0.5, 0.32)
stroke(ax, [x1 + 0.9, x1 + 0.9], [yb - 0.35, yb + 0.35], lw=1.5)          # up and down
chevron(ax, [x1 + 0.9, x1 + 0.9], [yb, yb + 0.38], size=0.15)
chevron(ax, [x1 + 0.9, x1 + 0.9], [yb, yb - 0.38], size=0.15)
waves((x1 + 0.22, yb), 1.05, 60, 120)

# --- LC circuit: coil and capacitor in a loop ----------------------------------------------------------
cx0, cx1, cy = 0.9, 3.1, 1.6                                                 # the coil, along x
u = np.linspace(0, 6 * 2 * np.pi, 600)
stroke(ax, cx0 + (cx1 - cx0) * u / u[-1] + 0.16 * np.sin(u), cy + 0.42 * np.cos(u), lw=1.6)
top = 3.15
stroke(ax, [cx0 + 0.0, 0.55, 0.55, 1.75], [cy + 0.42, cy + 0.42, top, top], lw=1.6)
stroke(ax, [cx1 + 0.0, 3.45, 3.45, 2.15], [cy + 0.42, cy + 0.42, top, top], lw=1.6)
stroke(ax, [1.75, 1.75], [top - 0.32, top + 0.32], lw=2.2)                     # capacitor plates
stroke(ax, [2.15, 2.15], [top - 0.32, top + 0.32], lw=2.2)
waves((2.0, 2.35), 1.75, -25, 25)

# --- magnetoelastic strip on its bias magnet -----------------------------------------------------------
sx0, sx1, sy = 5.5, 8.7, 2.35
fill(ax, Rectangle((sx0, sy - 0.07), sx1 - sx0, 0.14, fc=GREY + "33"))
stroke(ax, [sx0, sx1, sx1, sx0, sx0], [sy - 0.07, sy - 0.07, sy + 0.07, sy + 0.07, sy - 0.07], lw=1.6)
for xe in (sx0 - 0.18, sx1 + 0.18):                                         # the ends move along the strip
    stroke(ax, [xe, xe], [sy - 0.2, sy + 0.2], color=GREY, lw=1.1, ls=(0, (2, 2.5)))
for a, b in [((sx0 + sx1) / 2 - 0.2, sx0 + 0.35), ((sx0 + sx1) / 2 + 0.2, sx1 - 0.35)]:
    xs = np.linspace(a, b, 30)
    stroke(ax, xs, np.full_like(xs, sy + 0.42), lw=1.4)
    chevron(ax, xs, np.full_like(xs, sy + 0.42), size=0.15, lw=1.4)
magnet((sx0 + sx1) / 2, 1.45, 3.0, 0.3)
waves(((sx0 + sx1) / 2, sy), 1.95, -22, 22)

# labels
for x, y, s in [(2.2, 4.3, "torsion"), (7.1, 4.3, "cantilever"), (2.0, 0.65, "LC"),
                (7.1, 0.65, "magnetoelastic")]:
    text(ax, x, y, s, color=GREY, fontsize=11)

fig.savefig(HERE / "public" / "hero.svg", bbox_inches="tight", pad_inches=0.02, transparent=True,
            metadata={"Date": None})
