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


def chevron(ax, x, y, size=0.22, spread=30):
    """Open arrowhead at the end of the stroke (x, y), pointing along its last segment."""
    d = np.array([x[-1] - x[-4], y[-1] - y[-4]])
    d /= np.hypot(*d)
    for s in (spread, -spread):
        a = np.radians(180 + s)
        w = np.array([d[0] * np.cos(a) - d[1] * np.sin(a), d[0] * np.sin(a) + d[1] * np.cos(a)])
        stroke(ax, [x[-1], x[-1] + size * w[0]], [y[-1], y[-1] + size * w[1]])


fig, ax = canvas(4.3, 4)
c, r = np.array([1.6, 1.75]), 0.85

# The fill stays inside the outline, so the wobbly stroke covers its edge.
ax.add_patch(Wedge(c, 0.97 * r, 20, 200, fc=RED + "cc", ec="none"))          # north half
ax.add_patch(Wedge(c, 0.97 * r, 200, 380, fc=BLUE + "cc", ec="none"))        # south half
# Outline drawn slightly past its start; the joint lies under the ring in front of the sphere.
th = np.radians(np.linspace(196, 562, 200))
stroke(ax, c[0] + r * np.cos(th), c[1] + r * np.sin(th))
stroke(ax, [c[0], c[0] + 0.02], [c[1] + r, 3.85])                             # fibre

th = np.radians(np.linspace(195, 342, 100))                                  # rotation about the fibre
ex, ey = c[0] + 1.45 * r * np.cos(th), c[1] - 0.1 + 0.42 * r * np.sin(th)
stroke(ax, ex, ey, lw=1.7)
chevron(ax, ex, ey)

for i, rad in enumerate((1.5, 1.9, 2.3)):                                    # the field it radiates
    ax.add_patch(Arc(c, 2 * rad, 2 * rad, theta1=0, theta2=55, ec=PURPLE, lw=2.4 - 0.5 * i,
                     alpha=1 - 0.28 * i, capstyle="round"))

fig.savefig(HERE / "public" / "logo.svg", bbox_inches="tight", pad_inches=0.02, transparent=True,
            metadata={"Date": None})
