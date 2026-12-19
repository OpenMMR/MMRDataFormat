# Logo of the MMR Data Format: a magnetized sphere on its fibre, ringing, drawn in the style of the
# specification's figures. Writes docs/public/logo.svg.
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Arc, Circle, Wedge

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "spec" / "figures"))
from sketch import BLUE, INK, PURPLE, RED, arrow, canvas  # noqa: E402

fig, ax = canvas(4.3, 4)
c, r = (1.6, 1.75), 0.85
ax.plot([c[0], c[0]], [c[1] + r, 3.85], color=INK, lw=1.6)                      # fibre
ax.add_patch(Wedge(c, r, 20, 200, fc=RED + "cc", ec="none"))                    # north half
ax.add_patch(Wedge(c, r, 200, 380, fc=BLUE + "cc", ec="none"))                  # south half
ax.add_patch(Circle(c, r, fc="none", ec=INK, lw=2.0))
th = np.radians(np.linspace(200, 345, 80))                                     # rotation about the fibre
ex, ey = c[0] + 1.45 * r * np.cos(th), c[1] - 0.1 + 0.42 * r * np.sin(th)
ax.plot(ex[:-3], ey[:-3], color=INK, lw=1.6)
arrow(ax, (ex[-4], ey[-4]), (ex[-1], ey[-1]), lw=1.6, color=INK)
for i, rr in enumerate((1.5, 1.9, 2.3)):                                     # the field it radiates
    ax.add_patch(Arc(c, 2 * rr, 2 * rr, theta1=0, theta2=55, ec=PURPLE, lw=2.2 - 0.5 * i,
                     alpha=1 - 0.28 * i))
fig.savefig(HERE / "public" / "logo.svg", bbox_inches="tight", pad_inches=0.02, transparent=True,
            metadata={"Date": None})
