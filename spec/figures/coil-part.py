# A coil part (chapter 5.2, 5.3): its outline and winding pack in the part's own frame, the layers of the pack
# in cross-section, and a placement that puts the part into the global frame.
import numpy as np

from sketch import BLUE, GREY, INK, ORANGE, canvas, chevron, save, stroke, text

fig, ax = canvas(16, 6.6)


def rounded_rect(cx, cy, a, b, r, n=24):
    """Closed outline of an a × b rectangle with corner radius r, centred at (cx, cy)."""
    pts = []
    for (sx, sy, t0) in [(1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)]:
        t = np.radians(np.linspace(t0, t0 + 90, n))
        pts += list(zip(cx + sx * (a / 2 - r) + r * np.cos(t), cy + sy * (b / 2 - r) + r * np.sin(t)))
    pts.append(pts[0])
    return np.array(pts)


def arrow(p, q, color=INK, lw=1.5, size=0.18):
    xs, ys = np.linspace(p[0], q[0], 20), np.linspace(p[1], q[1], 20)
    stroke(ax, xs, ys, color=color, lw=lw)
    chevron(ax, xs, ys, size=size, color=color, lw=lw)


def dim(p, q, s, off, color=GREY):
    """Dimension line from p to q with arrowheads at both ends and its label s, offset off from the middle."""
    arrow(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), q, color=color, lw=1.0, size=0.13)
    arrow(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), p, color=color, lw=1.0, size=0.13)
    text(ax, (p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], s, fontsize=10, color=color)


# --- outline and winding pack, top view -------------------------------------------------------------
cx, cy, a, b, r, w = 2.7, 3.3, 3.6, 2.8, 0.5, 0.45
o = rounded_rect(cx, cy, a, b, r)
i = rounded_rect(cx, cy, a - 2 * w, b - 2 * w, max(r - w, 0.05))
ax.fill(np.r_[o[:, 0], i[::-1, 0]], np.r_[o[:, 1], i[::-1, 1]], color=BLUE + "33", lw=0)
stroke(ax, o[:, 0], o[:, 1], color=BLUE)
stroke(ax, i[:, 0], i[:, 1], color=BLUE, lw=1.2)
arrow((cx, cy), (cx + 0.75, cy), lw=1.4)
arrow((cx, cy), (cx, cy + 0.7), lw=1.4)
text(ax, cx + 0.95, cy - 0.05, "x", fontsize=11)
text(ax, cx - 0.25, cy + 0.65, "y", fontsize=11)
ax.plot([cx], [cy], "o", ms=5, mfc="white", mec=INK, mew=1.2)
text(ax, cx - 0.35, cy - 0.3, "z", fontsize=11)
dim((cx - a / 2, cy - b / 2 - 0.35), (cx + a / 2, cy - b / 2 - 0.35), "a", (0, -0.3))
dim((cx - a / 2 - 0.35, cy - b / 2), (cx - a / 2 - 0.35, cy + b / 2), "b", (-0.3, 0))
dim((cx + a / 2, cy + 0.6), (cx + a / 2 - w, cy + 0.6), "", (0, 0), color=INK)
text(ax, cx + a / 2 + 0.75, cy + 0.6, "width", fontsize=10)
text(ax, cx, 6.25, "outline + winding", fontsize=10.5, fontweight="bold")
text(ax, cx, 5.8, "in the part's own frame", fontsize=9.5, color=GREY)

# --- cross-section of the pack: layers [3, 2] -------------------------------------------------------
x0, y0, cw, ch = 7.0, 2.4, 0.5, 0.6
for k in range(3):
    for j in range(2):
        xs = [x0 + k * cw, x0 + (k + 1) * cw, x0 + (k + 1) * cw, x0 + k * cw, x0 + k * cw]
        ys = [y0 + j * ch, y0 + j * ch, y0 + (j + 1) * ch, y0 + (j + 1) * ch, y0 + j * ch]
        stroke(ax, xs, ys, color=BLUE, lw=1.3)
        ax.plot([x0 + (k + 0.5) * cw], [y0 + (j + 0.5) * ch], "o", ms=3.5, color=BLUE)
stroke(ax, [x0 - 0.6, x0 + 3 * cw + 0.6], [y0 + ch, y0 + ch], color=GREY, lw=0.9, ls=(0, (3, 3)))
text(ax, x0 + 3 * cw + 0.85, y0 + ch, "z = 0", fontsize=9.5, color=GREY, ha="left")
dim((x0, y0 - 0.35), (x0 + 3 * cw, y0 - 0.35), "width", (0, -0.32))
dim((x0 - 0.35, y0), (x0 - 0.35, y0 + 2 * ch), "height", (-0.85, 0))
text(ax, x0 + 0.75, 6.25, "layers [3, 2]", fontsize=10.5, fontweight="bold")
text(ax, x0 + 0.75, 5.8, "the pack in cross-section", fontsize=9.5, color=GREY)
text(ax, x0 + 0.75, 1.1, "turns / 6 in each layer", fontsize=9.5, color=GREY)

# --- placement in the global frame ------------------------------------------------------------------
g = np.array([11.3, 1.1])                                            # global origin, oblique view
for d, s, off in [((1.6, 0), "Y", (0.3, 0)), ((0, 1.6), "Z", (0, 0.3)), ((-0.75, -0.4), "X", (-0.3, -0.05))]:  # right-handed
    arrow(g, g + np.array(d), color=GREY, lw=1.2, size=0.14)
    text(ax, *(g + np.array(d) + np.array(off)), s, fontsize=10, color=GREY)
p = np.array([13.4, 3.6])                                            # placement origin
arrow(g, p, color=ORANGE, lw=1.3, size=0.16)
text(ax, 12.75, 2.0, "position_m", fontsize=10, color=ORANGE, ha="left")
t = np.linspace(0, 2 * np.pi, 120)                                   # the coil, tilted, seen obliquely
c, s_ = np.cos(np.radians(25)), np.sin(np.radians(25))
ex, ey = 1.3 * np.cos(t), 0.45 * np.sin(t)
stroke(ax, p[0] + c * ex - s_ * ey, p[1] + s_ * ex + c * ey, color=BLUE)
arrow(p, p + np.array([-0.45, 1.2]), color=INK, lw=1.5)
text(ax, p[0] - 0.55, p[1] + 1.5, "axis", fontsize=10.5)
arrow(p, p + np.array([1.05, 0.5]), color=INK, lw=1.5)
text(ax, p[0] + 1.35, p[1] + 0.6, "x", fontsize=10.5)
text(ax, 13.2, 6.25, "placement", fontsize=10.5, fontweight="bold")
text(ax, 13.2, 5.8, "into the global frame", fontsize=9.5, color=GREY)

save(fig, "coil-part")
