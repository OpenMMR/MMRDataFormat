# Profile mmr (chapter 4.3): a torsional MMR, its rotor restored by a fibre and the field of a fixed magnet, and a
# cantilever MMR whose bending mode translates and tilts the magnet at the tip.
import numpy as np
from matplotlib.patches import Wedge

from sketch import BLUE, GREY, INK, RED, canvas, chevron, fill, hatch, magnet, save, stroke, text

fig, ax = canvas(16, 6.4)


def sphere(c, r, angle=20):
    fill(ax, Wedge(c, r, angle, angle + 180, fc=RED + "cc"))
    fill(ax, Wedge(c, r, angle + 180, angle + 360, fc=BLUE + "cc"))
    t = np.linspace(0, 2 * np.pi, 160) + np.radians(angle + 180)
    stroke(ax, c[0] + r * np.cos(t), c[1] + r * np.sin(t))


def label(x, y, title, sub, ha="left"):
    text(ax, x, y + 0.2, title, fontsize=10.5, ha=ha, fontweight="bold")
    text(ax, x, y - 0.22, sub, fontsize=9.5, ha=ha, color=GREY)


def leader(p, q):
    stroke(ax, [p[0], q[0]], [p[1], q[1]], color=GREY, lw=1.0)


# --- torsional MMR ------------------------------------------------------------------------------------
rc, rr = np.array([3.0, 3.6]), 0.75                               # rotor
sc, sr = np.array([3.0, 1.45]), 0.42                              # stator, fixed to the housing
hatch(ax, 2.3, 3.7, 5.9, 6.13, 6)
stroke(ax, [rc[0], rc[0] + 0.01], [rc[1] + rr, 5.9])               # fibre
sphere(rc, rr, angle=-10)
th = np.radians(np.linspace(195, 333, 100))                       # torsion about the fibre
ex, ey = rc[0] + 1.55 * rr * np.cos(th), rc[1] - 0.05 + 0.4 * rr * np.sin(th)
stroke(ax, ex, ey, lw=1.6)
chevron(ax, ex, ey, size=0.2)
sphere(sc, sr, angle=-10)
stroke(ax, [sc[0], sc[0]], [0.62, sc[1] - sr], lw=1.6)
hatch(ax, 2.4, 3.6, 0.62, 0.39, 6)
label(5.0, 4.4, "bodies/rotor", "the magnet that moves")
leader((4.9, 4.4), (3.7, 4.0))
label(5.0, 1.6, "fixed/stator", "a magnet fixed to the housing")
leader((4.9, 1.6), (3.5, 1.5))
label(5.0, 2.95, "mode torsion", "rotation about the fibre")
leader((4.9, 2.95), (4.15, 3.25))

# --- cantilever MMR -----------------------------------------------------------------------------------
x0, x1, yb, d = 10.0, 13.4, 3.0, 0.8
hatch(ax, x0, x0 - 0.3, 2.1, 3.9, 6, horizontal=False)
s = np.linspace(0, 1, 60)
stroke(ax, x0 + (x1 - x0) * s, yb + 0 * s)
magnet(ax, x1 + 0.3, yb, 0.6, 0.36)
stroke(ax, x0 + (x1 - x0) * s, yb + d * (3 * s ** 2 - s ** 3) / 2, color=GREY, lw=1.2, ls=(0, (3, 3)))
tilt = np.arctan(1.5 * d / (x1 - x0))                              # slope of the deflected beam at the tip
mx, my = x1 + 0.3 * np.cos(tilt), yb + d + 0.3 * np.sin(tilt)
corners = [(-0.3, -0.18), (0.3, -0.18), (0.3, 0.18), (-0.3, 0.18), (-0.3, -0.18)]
stroke(ax, [mx + a * np.cos(tilt) - b * np.sin(tilt) for a, b in corners],
       [my + a * np.sin(tilt) + b * np.cos(tilt) for a, b in corners], color=GREY, lw=1.2, ls=(0, (3, 3)))
label(11.2, 5.4, "mode bending", "the magnet moves and tilts")
leader((13.3, 4.9), (13.65, 4.15))
label(11.9, 1.3, "bodies/tip", "the magnet at the free end")
leader((13.75, 1.8), (13.75, 2.75))
text(ax, 11.7, 2.75, "beam", fontsize=9.5, color=GREY)

save(fig, "profile-mmr")
