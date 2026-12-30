"""CREA's R chart style (rcrea's theme_crea_new and quicksave) for matplotlib.

Sizes follow R/crea_theme_new.R and R/quicksave.R in energyandcleanair/rcrea at 76e800c.
"""

from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import matplotlib as mpl
from cycler import cycler
from matplotlib import font_manager
from matplotlib.figure import Figure
from matplotlib.image import BboxImage
from matplotlib.transforms import Bbox, TransformedBbox
from PIL import Image

HERE = Path(__file__).parent
LOGO = HERE / "crea-logo-simple.png"

# pal_crea in rcrea, in the same order: it is also the default order for series.
CREA_COLORS = {
    "Dark blue": "#35416C",
    "Blue": "#8cc9D0",
    "Light blue": "#cce7eb",
    "Turquoise": "#27a59c",
    "Green": "#75b44c",
    "Dark gray": "#333333",
    "Light gray": "#cacaca",
    "Yellow": "#fff2cc",
    "Orange": "#f6b26b",
    "Red": "#cc0000",
    "Dark red": "#990000",
    "Black": "#000000",
    "Dark violet": "#351c75",
    "Dark purple": "#741b47",
}

FONT = "Source Sans 3"
TITLE_SIZE, TEXT_SIZE, AXIS_SIZE = 16, 12, 10
TEXT_COLOR = "#333333"  # grey20
GRID_COLOR = "#f2f2f2"  # grey95
LINEWIDTH = 72.27 / 25.4 * 72 / 96  # points in a ggplot2 linewidth of 1
BORDER = 0.5 * LINEWIDTH  # R draws 1, but clips the outer half

# Layout, in points
MARGIN = 10
PANEL_GAP = 0.5 / 2.54 * 72
CAP_HEIGHT, DESCENT = 0.66, 0.205  # of Source Sans 3, as a share of the font size
LINE_SPACING = 1.08
STRIP_MARGIN = 4  # above and below facet titles
KEY_SIZE, KEY_INSET = 15.6, 0.84  # legend keys, and the space around them
KEY_GAP = 6

DPI = 300
LOGO_HEIGHT = 0.035  # share of the figure height
LOGO_MARGIN = 0.01  # share of the figure width
GID = "crea-quicksave"  # marks what quicksave adds, so that saving again replaces it


@contextmanager
def crea_theme():
    """Use CREA's chart style for the charts made inside a `with` block.

    Other charts keep their own style: matplotlib's settings are restored at the end of the block.
    """
    _add_font()
    above, below = _text_box()
    with mpl.rc_context({
        "font.family": FONT,
        "font.size": TEXT_SIZE,
        "text.color": TEXT_COLOR,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "savefig.bbox": None,  # "tight" would change the image size
        "axes.facecolor": "white",
        "axes.prop_cycle": cycler(color=list(CREA_COLORS.values())),
        # Panel border and grid
        "axes.edgecolor": GRID_COLOR,
        "axes.linewidth": BORDER,
        "axes.axisbelow": True,
        "axes.grid": True,
        "grid.color": GRID_COLOR,
        "grid.linewidth": 0.4 * LINEWIDTH,
        "grid.linestyle": "-",
        "lines.linewidth": 0.5 * LINEWIDTH,
        "lines.solid_capstyle": "butt",
        # Facet titles
        "axes.titlesize": TEXT_SIZE,
        "axes.titleweight": "bold",
        "axes.titlecolor": CREA_COLORS["Dark blue"],
        "axes.titlelocation": "left",
        "axes.titlepad": STRIP_MARGIN + 1.9,
        # Axis titles and labels, without tick marks
        "axes.labelsize": AXIS_SIZE,
        "axes.labelcolor": TEXT_COLOR,
        "axes.labelpad": 10 + (DESCENT - below) * AXIS_SIZE,
        "xtick.labelsize": AXIS_SIZE,
        "ytick.labelsize": AXIS_SIZE,
        "xtick.color": TEXT_COLOR,
        "ytick.color": TEXT_COLOR,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "xtick.minor.size": 0,
        "ytick.minor.size": 0,
        "xtick.major.pad": 5.4 + BORDER / 2 + (CAP_HEIGHT - above) * AXIS_SIZE,
        "ytick.major.pad": 5.4,
        # Whichever is closest to the middle of the digits
        "ytick.alignment": "center" if abs(above - below - CAP_HEIGHT) < abs(above - CAP_HEIGHT) else "center_baseline",
        # Legend
        "legend.frameon": False,
        "legend.fontsize": TEXT_SIZE,
    }):
        yield


@lru_cache(maxsize=None)
def _add_font():
    for name in ("SourceSans3-Regular.otf", "SourceSans3-Bold.otf"):
        font_manager.fontManager.addfont(HERE / "fonts" / name)


@crea_theme()
def quicksave(fig, file, title=None, subtitle=None, caption=None, width=10, height=7, legend="bottom"):
    """Lay the figure out like rcrea's quicksave, add the CREA logo and save it at 300 dpi.

    Labelled series get one legend, in the order they were drawn, unless the figure already has a legend.
    Line breaks in the texts are kept. Unlike in R, long captions are wrapped; titles and subtitles are not.

    Parameters
    ----------
    fig : matplotlib.figure.Figure
        The figure to save, made inside `with crea_theme():`. The saving itself can be outside.

    file : str or pathlib.Path
        Where to save the figure. The extension sets the format.

    title, subtitle, caption : str, optional
        Texts for the whole figure. For facet titles, use ax.set_title().

    width, height : float, optional
        Size in inches. Default is 10 x 7.

    legend : {"bottom", "top"}, optional
        Where to put the legend: below the panels, or between the subtitle and the panels.
    """
    if legend not in ("bottom", "top"):
        raise ValueError(f"legend must be 'bottom' or 'top', not {legend!r}")
    _check_supported(fig)
    for artist in fig.findobj(lambda a: a.get_gid() == GID):
        artist.remove()
    fig.set_layout_engine("none")
    fig.set_size_inches(width, height)
    screen_dpi = fig.dpi
    fig.set_dpi(DPI)  # text sizes are rounded to pixels, so measure at the final resolution

    top = height * 72 - MARGIN
    if title:
        top = _add_text(fig, title, top, TITLE_SIZE, color=CREA_COLORS["Dark blue"], weight="bold") - 6
    if subtitle:
        top = _add_text(fig, subtitle, top, TEXT_SIZE) - 15
    bottom = MARGIN
    if caption:
        caption = _wrap_caption(fig, caption)
        bottom += _text_height(caption, TEXT_SIZE)
        _add_text(fig, caption, bottom, TEXT_SIZE)
        bottom += 20
    keys = _add_legend(fig)
    if keys:
        keys_height = keys.get_window_extent().height * 72 / DPI
        if legend == "top":
            keys_bottom = top - keys_height
            top = keys_bottom - 12
        else:
            keys_bottom = bottom
            bottom += keys_height + 12

    _fit_axes(fig, bottom, top)
    if keys:
        panels = [ax.get_position() for ax in fig.axes]
        center = (min(p.x0 for p in panels) + max(p.x1 for p in panels)) / 2
        keys.set_bbox_to_anchor((center, keys_bottom / (height * 72)), fig.transFigure)
    _add_logo(fig)
    fig.set_dpi(screen_dpi)
    fig.savefig(file, dpi=DPI)


def _check_supported(fig):
    """Refuse what would otherwise be drawn on top of the chart."""
    engine = fig.get_layout_engine()
    if engine and not engine.adjust_compatible:
        raise ValueError("quicksave arranges the figure itself: create it without layout='constrained'")
    if fig.get_suptitle() or fig.get_supxlabel() or fig.get_supylabel():
        raise ValueError("Use quicksave's title and ax.set_xlabel() or ax.set_ylabel() instead of fig.suptitle() etc.")
    if not all(ax.get_subplotspec() for ax in fig.axes):
        raise ValueError("quicksave can only arrange subplots. For a colour bar, use fig.colorbar(..., ax=ax) with one "
                         "subplot, or give it its own subplot with cax=")


def _text_box():
    """How far matplotlib's text boxes reach above and below the baseline, as a share of the font size.

    R goes by the height of the capitals. matplotlib's boxes are taller, and by how much depends on its version.
    """
    box = Figure(dpi=72).text(0, 0, "lp", size=100, family=FONT).get_window_extent()
    return box.y1 / 100, -box.y0 / 100


def _text_height(text, size):
    return (text.count("\n") * LINE_SPACING + CAP_HEIGHT + DESCENT) * size


def _add_text(fig, text, top, size, **style):
    """Draw left-aligned text below `top` and return where it ends."""
    height = fig.get_figheight() * 72
    for i, line in enumerate(text.split("\n")):
        baseline = top - (i * LINE_SPACING + CAP_HEIGHT) * size
        fig.text(MARGIN / (fig.get_figwidth() * 72), baseline / height, line, size=size, va="baseline", gid=GID, **style)
    return top - _text_height(text, size)


def _wrap_caption(fig, caption):
    """Wrap a caption that would run under the logo or off the page. One that fits is returned as it is."""
    page, logo = fig.get_figwidth() * 72, _logo_box(fig)
    beside_logo = logo.x0 * page - LOGO_MARGIN * page - MARGIN
    logo_top = logo.y1 * fig.get_figheight() * 72

    def text_width(text):
        artist = fig.text(0, 0, text, size=TEXT_SIZE)
        width = artist.get_window_extent().width * 72 / DPI
        artist.remove()
        return width

    lines = caption.split("\n")
    if all(
        text_width(line) <= (beside_logo if MARGIN + i * LINE_SPACING * TEXT_SIZE < logo_top else page - 2 * MARGIN)
        for i, line in enumerate(reversed(lines))
    ):
        return caption
    wrapped = []
    for line in lines:
        words = line.split(" ")
        wrapped.append(words[0])
        for word in words[1:]:
            if text_width(f"{wrapped[-1]} {word}") <= beside_logo:
                wrapped[-1] += f" {word}"
            else:
                wrapped.append(word)
    return "\n".join(wrapped)


def _add_legend(fig):
    if fig.legends or any(ax.get_legend() for ax in fig.axes):
        return None
    entries = {}
    for ax in fig.axes:
        for handle, label in zip(*ax.get_legend_handles_labels()):
            entries.setdefault(label, handle)
    if not entries:
        return None
    rows = -(-len(entries) // 5)  # ggplot2 puts at most five entries in a row
    legend = fig.legend(
        entries.values(), entries.keys(), loc="lower center", ncols=-(-len(entries) // rows),
        borderpad=KEY_INSET / TEXT_SIZE, borderaxespad=0,
        handlelength=KEY_SIZE / TEXT_SIZE, handleheight=1.623,  # matplotlib's units: gives KEY_SIZE
        handletextpad=(KEY_GAP + KEY_INSET) / TEXT_SIZE, columnspacing=(KEY_GAP + KEY_INSET) / TEXT_SIZE,
        labelspacing=(KEY_GAP + 2 * KEY_INSET) / TEXT_SIZE,
    )
    for line in legend.get_lines():  # level with the middle of the text, as in R
        line.set_ydata([CAP_HEIGHT / 2 * TEXT_SIZE] * len(line.get_ydata()))
    legend.set_gid(GID)
    return legend


def _fit_axes(fig, bottom, top):
    """Fit the subplots with their labels between `bottom` and `top` (in points), spaced like R's facets."""
    width, height = fig.get_size_inches() * 72
    to_points = 72 / DPI
    axes = fig.axes
    if not axes:
        return
    above, below = _text_box()
    extra_above, extra_below = (above - CAP_HEIGHT) * AXIS_SIZE, (below - DESCENT) * AXIS_SIZE
    for ax in axes:
        if ax.xaxis.labelpad == mpl.rcParams["axes.labelpad"]:
            ax.xaxis.labelpad -= extra_above
    for _ in range(2):  # the labels can change once the axes have their new size
        # How far labels stick out of their subplot, at the edges of the figure and between subplots
        out = dict.fromkeys(("left", "right", "bottom", "top"), 0)
        between = dict(out)
        for ax in axes:
            spec = ax.get_subplotspec().get_topmost_subplotspec()
            cell = spec.get_position(fig).transformed(fig.transFigure)
            x_labels = ax.xaxis.get_tightbbox() or cell
            y_labels = ax.yaxis.get_tightbbox() or cell
            titles = [t for t in map(ax.get_title, ("left", "center", "right")) if t]
            strip = max((_text_height(t, TEXT_SIZE) + 2 * STRIP_MARGIN for t in titles), default=0)
            y_title = extra_above / to_points if ax.get_ylabel() else 0
            # x labels may stick out into the margin, as in R, but not beyond it
            sizes = {
                "left": max(cell.x0 - y_labels.x0 - y_title, cell.x0 - x_labels.x0 - MARGIN / to_points) * to_points,
                "right": max(y_labels.x1 - cell.x1, x_labels.x1 - cell.x1 - MARGIN / to_points) * to_points,
                "bottom": (cell.y0 - x_labels.y0) * to_points - extra_below,
                "top": max((x_labels.y1 - cell.y1) * to_points, strip),
            }
            at_edge = {
                "left": spec.is_first_col(), "right": spec.is_last_col(),
                "bottom": spec.is_last_row(), "top": spec.is_first_row(),
            }
            for side, size in sizes.items():
                sides = out if at_edge[side] else between
                sides[side] = max(sides[side], size)
        rows, columns = axes[0].get_subplotspec().get_topmost_subplotspec().get_gridspec().get_geometry()
        left, right = MARGIN + BORDER / 2 + out["left"], width - MARGIN - BORDER / 2 - out["right"]
        low, high = bottom + BORDER / 2 + out["bottom"], top - BORDER / 2 - out["top"]
        gap_x = PANEL_GAP + BORDER + between["left"] + between["right"]
        gap_y = PANEL_GAP + BORDER + between["bottom"] + between["top"]
        fig.subplots_adjust(
            left=left / width, right=right / width, bottom=low / height, top=high / height,
            # matplotlib wants the gaps as a share of the size of one subplot
            wspace=gap_x * columns / (right - left - gap_x * (columns - 1)),
            hspace=gap_y * rows / (high - low - gap_y * (rows - 1)),
        )


def _logo_box(fig):
    """Where the logo goes, as shares of the figure."""
    width, height = fig.get_size_inches()
    with Image.open(LOGO) as logo:
        logo_width = LOGO_HEIGHT * height * logo.width / logo.height / width
    return Bbox.from_bounds(1 - LOGO_MARGIN - logo_width, LOGO_MARGIN * width / height, logo_width, LOGO_HEIGHT)


def _add_logo(fig):
    image = BboxImage(TransformedBbox(_logo_box(fig), fig.transFigure), gid=GID)
    image.set_data(Image.open(LOGO))
    fig.add_artist(image)
