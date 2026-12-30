import subprocess
import sys

import matplotlib
import matplotlib.backend_bases
import matplotlib.colors

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib import font_manager
from PIL import Image

from crea_graphics.style import CREA_COLORS, crea_theme, quicksave

TEXTS = {"title": "A title", "subtitle": "A subtitle", "caption": "Source: CREA\nSecond line"}


@pytest.fixture(autouse=True)
def theme():
    with crea_theme():
        yield
    plt.close("all")


def line_chart(ncols=1):
    fig, axes = plt.subplots(ncols=ncols, sharey=True, squeeze=False)
    for ax in axes.flat:
        ax.plot([0, 1], [0, 1], label="Wind")
        ax.plot([0, 1], [1, 0], label="Solar")
        ax.set(xlabel="Year", ylabel="TWh")
    return fig


def pixels(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(int)


def ink(image):
    """Left, right, top and bottom of everything that is not white."""
    rows, columns = np.where(image.min(axis=2) < 200)
    return columns.min(), columns.max(), rows.min(), rows.max()


def test_importing_the_style_does_not_change_matplotlib():
    code = (
        "import matplotlib as m; before = dict(m.rcParams); import crea_graphics.style; "
        "assert before == dict(m.rcParams)"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


def test_the_theme_and_saving_leave_other_charts_alone(tmp_path):
    with matplotlib.rc_context():
        matplotlib.rcdefaults()
        before = dict(matplotlib.rcParams)
        with crea_theme():
            fig = line_chart()
            assert dict(matplotlib.rcParams) != before
        assert dict(matplotlib.rcParams) == before
        quicksave(fig, tmp_path / "chart.png", **TEXTS)
        assert dict(matplotlib.rcParams) == before


def test_saving_outside_the_block_gives_the_same_chart(tmp_path):
    quicksave(line_chart(3), tmp_path / "inside.png", **TEXTS)
    with matplotlib.rc_context():
        matplotlib.rcdefaults()
        with crea_theme():
            fig = line_chart(3)
        quicksave(fig, tmp_path / "outside.png", **TEXTS)
    assert (pixels(tmp_path / "inside.png") == pixels(tmp_path / "outside.png")).all()


def test_theme_uses_the_bundled_font():
    for weight in ("regular", "bold"):
        path = font_manager.findfont(font_manager.FontProperties(weight=weight), fallback_to_default=False)
        assert "crea_graphics" in path and weight in path.lower()


def test_series_follow_the_order_of_the_r_palette():
    fig = line_chart()
    assert [line.get_color() for line in fig.axes[0].lines] == [CREA_COLORS["Dark blue"], CREA_COLORS["Blue"]]


def test_quicksave_writes_10_by_7_inches_at_300_dpi(tmp_path):
    quicksave(line_chart(), tmp_path / "chart.png", **TEXTS)
    image = Image.open(tmp_path / "chart.png")
    assert image.size == (3000, 2100)
    assert image.info["dpi"] == pytest.approx((300, 300), abs=0.1)


def test_logo_is_bottom_right(tmp_path):
    fig, ax = plt.subplots()
    ax.axis("off")
    quicksave(fig, tmp_path / "chart.png")
    left, right, top, bottom = ink(pixels(tmp_path / "chart.png"))
    # 1% of the width from the edges and 3.5% of the height tall, including the logo file's thin transparent margin
    assert (right, bottom) == pytest.approx((3000 * 0.99, 2100 - 3000 * 0.01), abs=12)
    assert bottom - top == pytest.approx(2100 * 0.035, abs=20)


@pytest.mark.parametrize("ncols", [1, 3])
def test_margins_are_10_points(tmp_path, ncols):
    fig = line_chart(ncols)
    quicksave(fig, tmp_path / "chart.png", **TEXTS)
    image = pixels(tmp_path / "chart.png")
    margin = 10 / 72 * 300
    panels = [ax.get_position() for ax in fig.axes if ax.get_xlabel()]
    top = round(2100 * (1 - panels[0].y1))
    assert ink(image[:top])[0] == pytest.approx(margin, abs=5)  # title and subtitle
    assert ink(image[top:1800])[0] == pytest.approx(margin, abs=5)  # y-axis title
    assert ink(image[1900:, :2000])[0] == pytest.approx(margin, abs=5)  # caption
    assert max(p.x1 for p in panels) * 3000 == pytest.approx(3000 - margin, abs=5)


def test_nothing_overlaps(tmp_path):
    quicksave(line_chart(), tmp_path / "chart.png", **TEXTS)
    # Left of the logo, white rows separate: title, subtitle, panel, tick labels, axis title, legend, caption (2)
    rows = (pixels(tmp_path / "chart.png")[:, :2600].min(axis=2) < 246).any(axis=1).astype(int)
    assert (np.diff(rows) == 1).sum() == 8


def test_long_labels_are_not_cut_off(tmp_path):
    fig, ax = plt.subplots()
    ax.barh(["A country with a really long name", "B"], [1, 2])
    ax.set_xticks([0, 2], ["0", "a very long label at the edge"])
    quicksave(fig, tmp_path / "chart.png")
    image = pixels(tmp_path / "chart.png")
    assert image[:, 0].min() == 255 and image[:, -1].min() == 255


def test_facets_share_one_legend(tmp_path):
    fig = line_chart(3)
    quicksave(fig, tmp_path / "chart.png")
    assert [text.get_text() for text in fig.legends[0].get_texts()] == ["Wind", "Solar"]


def test_legend_on_top_sits_between_the_subtitle_and_the_panels(tmp_path):
    fig = line_chart(3)
    quicksave(fig, tmp_path / "chart.png", **TEXTS, legend="top")
    image = pixels(tmp_path / "chart.png")
    left, right = fig.axes[0].get_position().x0 * 3000, fig.axes[-1].get_position().x1 * 3000
    panels = round(2100 * (1 - fig.axes[0].get_position().y1))
    rows = (image[:panels - 5].min(axis=2) < 200).any(axis=1).astype(int)
    assert (np.diff(rows) == 1).sum() == 3  # title, subtitle, legend
    legend = ink(image[np.flatnonzero(np.diff(rows) == 1)[-1]:panels - 5])
    assert (legend[0] + legend[1]) / 2 == pytest.approx((left + right) / 2, abs=10)


def test_other_legend_positions_are_refused(tmp_path):
    with pytest.raises(ValueError, match="left"):
        quicksave(line_chart(), tmp_path / "chart.png", legend="left")


def test_legend_order_can_differ_from_the_stacking_order(tmp_path):
    fig, ax = plt.subplots()
    colors = {"Hydro": CREA_COLORS["Dark blue"], "Wind": CREA_COLORS["Turquoise"]}
    for source, color in colors.items():
        ax.bar(0, 0, color=color, label=source)
    ax.bar([0, 1], [1, 2], color=colors["Wind"])
    ax.bar([0, 1], [2, 1], bottom=[1, 2], color=colors["Hydro"])
    quicksave(fig, tmp_path / "chart.png")
    legend = fig.legends[0]
    assert [text.get_text() for text in legend.get_texts()] == list(colors)
    assert [matplotlib.colors.to_hex(key.get_facecolor()) for key in legend.get_patches()] == [c.lower() for c in colors.values()]


def test_your_own_legend_is_kept(tmp_path):
    fig = line_chart()
    legend = fig.axes[0].legend(loc="upper left")
    quicksave(fig, tmp_path / "chart.png")
    assert fig.axes[0].get_legend() is legend and not fig.legends


def test_saving_twice_gives_the_same_chart(tmp_path):
    fig = line_chart(3)
    quicksave(fig, tmp_path / "first.png", **TEXTS)
    quicksave(fig, tmp_path / "second.png", **TEXTS)
    assert (pixels(tmp_path / "first.png") == pixels(tmp_path / "second.png")).all()


def test_your_settings_do_not_change_the_size(tmp_path):
    with matplotlib.rc_context({"savefig.bbox": "tight"}):
        quicksave(line_chart(), tmp_path / "chart.png")
    assert Image.open(tmp_path / "chart.png").size == (3000, 2100)


def test_log_axes_have_no_tick_marks():
    fig, ax = plt.subplots()
    ax.semilogy([1, 1000])
    assert {tick.tick1line.get_markersize() for tick in ax.yaxis.get_minor_ticks()} == {0}


def test_you_can_keep_drawing_after_saving(tmp_path):
    fig, ax = plt.subplots()
    quicksave(fig, tmp_path / "chart.png")
    assert plt.gca() is ax


def test_a_failed_save_leaves_the_figure_as_it_was(tmp_path):
    fig = line_chart()
    dpi = fig.dpi
    with pytest.raises(FileNotFoundError):
        quicksave(fig, tmp_path / "missing" / "chart.png")
    assert fig.dpi == dpi


def refused(kind):
    fig, axes = plt.subplots(ncols=2, layout="constrained" if kind == "constrained" else None)
    if kind == "colour bar":
        fig.colorbar(axes[0].pcolormesh([[0, 1]]), ax=axes)
    elif kind == "add_axes":
        fig.add_axes([0.5, 0.5, 0.2, 0.2])
    elif kind != "constrained":
        getattr(fig, kind)("A text")
    return fig


@pytest.mark.parametrize("kind", ["constrained", "colour bar", "add_axes", "suptitle", "supxlabel", "supylabel"])
def test_what_would_overlap_is_refused(tmp_path, kind):
    with pytest.raises(ValueError):
        quicksave(refused(kind), tmp_path / "chart.png")


def test_figures_made_without_pyplot(tmp_path):
    fig = matplotlib.figure.Figure()
    fig.canvas = matplotlib.backend_bases.FigureCanvasBase(fig)  # like the pdf and svg backends: no renderer
    fig.subplots().plot([0, 1])
    quicksave(fig, tmp_path / "chart.png")


def caption_lines(fig):
    return [text.get_text() for text in fig.texts]


@pytest.mark.parametrize("size", [(10, 7), (5, 3.5), (16, 9)])
def test_long_captions_are_wrapped_clear_of_the_logo(tmp_path, size):
    fig = line_chart()
    caption = "Source: " + "made-up data " * 20 + "\nMethod: " + "a long note " * 20
    size = {"width": size[0], "height": size[1]}
    quicksave(fig, tmp_path / "short.png", caption="Source", **size)
    quicksave(fig, tmp_path / "long.png", caption=caption, **size)
    lines = caption_lines(fig)
    assert " ".join(lines).split() == caption.split()
    assert any(line.startswith("Method:") for line in lines)  # line breaks made by hand are kept
    short, long = pixels(tmp_path / "short.png"), pixels(tmp_path / "long.png")
    logo = np.s_[-int(300 * (0.01 * size["width"] + 0.035 * size["height"])):, int(-300 * (0.01 * size["width"] + 0.12 * size["height"])):]
    assert (short[logo] == long[logo]).all()


def test_captions_that_fit_are_not_changed(tmp_path):
    fig = line_chart()
    above_the_logo = "Source: " + "x" * 105  # as wide as the page, but higher than the logo
    caption = f"{above_the_logo}\nTwo  spaces\nLast line"
    quicksave(fig, tmp_path / "chart.png", caption=caption)
    assert caption_lines(fig) == caption.split("\n")


@pytest.mark.parametrize("extension", ["pdf", "svg"])
def test_vector_formats(tmp_path, extension):
    quicksave(line_chart(), tmp_path / f"chart.{extension}", **TEXTS)
    assert (tmp_path / f"chart.{extension}").stat().st_size > 1000
