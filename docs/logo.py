# Logo of the MMR Data Format: a magnetized sphere on its fibre, ringing, drawn in the style of the
# specification's figures. Writes docs/public/logo.svg.
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Arc, Wedge

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "spec" / "figures"))
from sketch import BLUE, INK, PURPLE, RED, canvas  # noqa: E402

LW = 2.0


def stroke(ax, x, y, **kw):
    kw.setdefault("color", INK)
    kw.setdefault("lw", LW)
    ax.plot(x, y, solid_capstyle="round", solid_joinstyle="round", **kw)


def chevron(ax, x, y, size=0.24, spread=32):
    """Open arrowhead at the end of the stroke (x, y): one V-shaped stroke along the stroke's final direction."""
    d = np.array([x[-1] - x[-25], y[-1] - y[-25]])   # chord: the direction the eye reads
    d /= np.hypot(*d)
    wings = []
    for s in (spread, -spread):
        a = np.radians(180 + s)
        wings.append([x[-1] + size * (d[0] * np.cos(a) - d[1] * np.sin(a)),
                      y[-1] + size * (d[0] * np.sin(a) + d[1] * np.cos(a))])
    (line,) = ax.plot([wings[0][0], x[-1], wings[1][0]], [wings[0][1], y[-1], wings[1][1]], color=INK, lw=1.7,
                      solid_capstyle="round", solid_joinstyle="round")
    line.set_sketch_params(scale=0.3, length=40, randomness=2)   # a short stroke barely wobbles


fig, ax = canvas(4.3, 4)
c, r = np.array([1.6, 1.75]), 0.85

# The fill stays inside the outline, so the wobbly stroke covers its edge.
ax.add_patch(Wedge(c, 0.97 * r, 20, 200, fc=RED + "cc", ec="none"))          # north half
ax.add_patch(Wedge(c, 0.97 * r, 200, 380, fc=BLUE + "cc", ec="none"))        # south half
# Ring about the fibre (front half), and where it crosses the outline on the left.
th = np.radians(np.linspace(195, 333, 100))
ex, ey = c[0] + 1.6 * r * np.cos(th), c[1] - 0.1 + 0.42 * r * np.sin(th)
cross = np.arctan2(ey - c[1], ex - c[0])[np.argmin(np.abs(np.hypot(ex - c[0], ey - c[1]) - r))]

# Outline: one closed turn that starts and ends under the ring, so the joint is hidden.
t = np.linspace(cross, cross + 2 * np.pi, 240)
stroke(ax, c[0] + r * np.cos(t), c[1] + r * np.sin(t))
stroke(ax, [c[0], c[0] + 0.02], [c[1] + r, c[1] + r + 0.7])                       # fibre

stroke(ax, ex, ey, lw=1.7)                                                    # rotation about the fibre
chevron(ax, ex, ey)

for i, rad in enumerate((1.5, 1.9, 2.3)):                                    # the field it radiates
    ax.add_patch(Arc(c, 2 * rad, 2 * rad, theta1=0, theta2=55, ec=PURPLE, lw=2.4 - 0.5 * i,
                     alpha=1 - 0.28 * i, capstyle="round"))

fig.savefig(HERE / "public" / "logo.svg", bbox_inches="tight", pad_inches=0.02, transparent=True,
            metadata={"Date": None})
