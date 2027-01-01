# From part to channel (chapter 5.2 to 5.4), with the 2 × 2 array of array4-fieldsystem.mmr: one part placed four
# times, one transmit channel per placement, and a measurement referring to the channels by row.
import numpy as np

from sketch import BLUE, GREY, INK, ORANGE, canvas, chevron, save, stroke, text

fig, ax = canvas(16, 5.6)


def box(x, y, w, h, color=INK, lw=1.5):
    stroke(ax, [x, x + w, x + w, x, x], [y, y, y + h, y + h, y], color=color, lw=lw)


def square(cx, cy, s, color=BLUE, lw=1.5):
    box(cx - s / 2, cy - s / 2, s, s, color=color, lw=lw)
    box(cx - s / 2 + 0.12, cy - s / 2 + 0.12, s - 0.24, s - 0.24, color=color, lw=0.9)


def flow(p, q):
    xs, ys = np.linspace(p[0], q[0], 20), np.linspace(p[1], q[1], 20)
    stroke(ax, xs, ys, lw=1.4)
    chevron(ax, xs, ys, size=0.18, lw=1.4)


def heading(x, s, sub):
    text(ax, x, 5.25, s, fontsize=10.5, fontweight="bold")
    text(ax, x, 4.82, sub, fontsize=9.5, color=GREY)


# part
square(1.6, 2.6, 1.3)
text(ax, 1.6, 1.45, "square", fontsize=10)
text(ax, 1.6, 1.0, "25 mm, 20 turns", fontsize=9.5, color=GREY)
heading(1.6, "parts", "one per design")
flow((2.55, 2.6), (3.7, 2.6))

# placements
names = [["c12", "c22"], ["c11", "c21"]]
for i, y in enumerate((3.3, 1.9)):
    for j, x in enumerate((4.6, 5.9)):
        square(x, y, 0.95)
        text(ax, x, y, names[i][j], fontsize=9.5)
text(ax, 5.25, 0.95, "position, axis, x", fontsize=9.5, color=GREY)
heading(5.25, "placements", "four instances")
flow((6.75, 2.67), (7.95, 2.67))

# transmit channels
rows = ["tx1  =  1 · c11", "tx2  =  1 · c21", "tx3  =  1 · c12", "tx4  =  1 · c22"]
for k, s in enumerate(rows):
    text(ax, 8.2, 3.6 - 0.62 * k, s, fontsize=10, ha="left")
heading(9.45, "tx/channels", "sums of placements")
flow((11.25, 2.67), (12.25, 2.67))

# the measurement
for k in range(4):
    text(ax, 12.5, 3.6 - 0.62 * k, f"tx{k + 1}", fontsize=10, ha="left")
    text(ax, 13.6, 3.6 - 0.62 * k, f"source {k}", fontsize=10, ha="left", color=ORANGE)
heading(13.9, "/setup/txChannels", "refers by row, from 0")

save(fig, "coil-chain")
