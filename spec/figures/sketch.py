"""Shared style of the specification's figures: hand-drawn look (matplotlib xkcd mode), Kalam font."""
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch

HERE = Path(__file__).resolve().parent
for f in (HERE / "fonts").glob("Kalam-*.ttf"):
    font_manager.fontManager.addfont(str(f))

INK = "#222222"
BLUE, GREEN, ORANGE, PURPLE, GREY, RED = "#2C6FB7", "#2E8B57", "#D9822B", "#8E44AD", "#5B6770", "#C0392B"


def canvas(width_cm, height_cm):
    """A figure with one axis in centimetre coordinates, origin bottom left."""
    plt.xkcd(scale=0.8, length=120, randomness=2)
    plt.rcParams.update({"font.family": "Kalam", "font.size": 11, "path.effects": [],
                         "lines.linewidth": 1.4, "lines.solid_capstyle": "round",
                         "lines.solid_joinstyle": "round", "svg.hashsalt": "mmr", "svg.fonttype": "path"})
    fig, ax = plt.subplots(figsize=(width_cm / 2.54, height_cm / 2.54))
    ax.set_xlim(0, width_cm)
    ax.set_ylim(0, height_cm)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def text(ax, x, y, s, **kw):
    kw.setdefault("ha", "center")
    kw.setdefault("va", "center")
    kw.setdefault("color", INK)
    ax.text(x, y, s, **kw)


def arrow(ax, p, q, color=INK, rad=0.0, lw=1.3, style="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=11, color=color, lw=lw,
                                 connectionstyle=f"arc3,rad={rad}", linestyle=ls, capstyle="round",
                                 joinstyle="round"))


def save(fig, name):
    """Writes spec/figures/<name>.svg (text as paths, no date, so rebuilds give the same file)."""
    fig.savefig(HERE / f"{name}.svg", bbox_inches="tight", pad_inches=0.05, metadata={"Date": None})
