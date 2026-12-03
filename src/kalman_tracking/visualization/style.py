"""Shared look of all figures: inks, the categorical colour order and matplotlib settings.

The categorical order is validated for colour-vision deficiency on adjacent pairs (lines
and bars). Scatter-like charts, where every pair of colours meets, may use only the first
ALL_PAIRS_LIMIT colours.
"""

from pathlib import Path

from matplotlib.axes import Axes
from matplotlib.figure import Figure

INK = "#191919"
INK_SECONDARY = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
SURFACE = "#ffffff"
SHADE = "#efefef"  # neutral background band, e.g. the time of a turn
CATEGORICAL = (
    "#257de0",  # blue
    "#f47230",  # orange
    "#00b894",  # aqua
    "#f2a600",  # yellow
    "#ee7fac",  # magenta
    "#008a17",  # green
    "#6a4ce2",  # violet
    "#ec4647",  # red
)
ALL_PAIRS_LIMIT = 3

STYLE = {
    "font.size": 8.5,
    "axes.titlesize": 9.0,
    "axes.titlecolor": INK,
    "axes.labelcolor": INK,
    "axes.edgecolor": AXIS,
    "axes.linewidth": 0.8,
    "xtick.color": INK_SECONDARY,
    "ytick.color": INK_SECONDARY,
    "xtick.major.size": 2.5,
    "ytick.major.size": 2.5,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "legend.frameon": False,
    "figure.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "savefig.dpi": 150,
}


def tidy(ax: Axes, grid_axis: str = "y") -> None:
    """Hide the top and right spines and draw a light grid behind the data."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(True, axis=grid_axis)
    ax.set_axisbelow(True)


def save(figure: Figure, path: str | Path) -> Path:
    """Save the figure, creating its folder if needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path)
    return path
