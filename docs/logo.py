# Logo of the MMR Data Format: a magnetized sphere on its fibre, ringing, drawn in the style of the
# specification's figures. Writes docs/public/logo.svg.
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Arc, Wedge

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "spec" / "figures"))
from sketch import BLUE, PURPLE, RED, canvas, chevron, fill, stroke  # noqa: E402

fig, ax = canvas(4.3, 4)
c, r = np.array([1.6, 1.75]), 0.85

fill(ax, Wedge(c, r, 20, 200, fc=RED + "cc"))                                 # north half
fill(ax, Wedge(c, r, 200, 380, fc=BLUE + "cc"))                               # south half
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
