import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib import font_manager
from PIL import Image

import crea_graphics.style
from crea_graphics.style import CREA_COLORS, apply_theme, quicksave

TEXTS = {"title": "A title", "subtitle": "A subtitle", "caption": "Source: CREA\nSecond line"}


@pytest.fixture(autouse=True)
def theme():
    with matplotlib.rc_context():
        apply_theme()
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


def test_logo_is_bottom_right_at_3_5_percent_of_the_height(tmp_path):
    fig, ax = plt.subplots()
    ax.axis("off")
    quicksave(fig, tmp_path / "chart.png")
    left, right, top, bottom = ink(pixels(tmp_path / "chart.png"))
    # The logo file has a thin transparent margin, so work out where its artwork should end up
    logo = Image.open(Path(crea_graphics.style.__file__).parent / "crea-logo-simple.png")
    scale = 2100 * 0.035 / logo.height
    art_left, art_top, art_right, art_bottom = (scale * edge for edge in logo.getchannel("A").getbbox())
    corner = 3000 * 0.99 - scale * logo.width, 2100 - 3000 * 0.01 - scale * logo.height
    expected = corner[0] + art_left, corner[0] + art_right, corner[1] + art_top, corner[1] + art_bottom
    assert (left, right, top, bottom) == pytest.approx(expected, abs=2)


@pytest.mark.parametrize("ncols", [1, 3])
def test_nothing_overlaps_and_the_margins_are_10_points(tmp_path, ncols):
    fig = line_chart(ncols)
    quicksave(fig, tmp_path / "chart.png", **TEXTS)
    renderer = fig.canvas.get_renderer()
    points = 72 / fig.dpi
    title, subtitle, *caption = [text.get_window_extent(renderer) for text in fig.texts]
    legend = fig.legends[0].get_window_extent(renderer)
    axes = [ax.get_tightbbox(renderer) for ax in fig.axes if ax.get_xlabel()]
    assert title.x0 * points == pytest.approx(10, abs=1)
    assert min(box.x0 for box in axes) * points == pytest.approx(10, abs=1)
    assert max(ax.get_window_extent().x1 for ax in fig.axes if ax.get_xlabel()) * points == pytest.approx(710, abs=1)
    assert title.y0 > subtitle.y1 - 5 and subtitle.y0 > max(box.y1 for box in axes)
    assert min(box.y0 for box in axes) > legend.y1 and legend.y0 > max(box.y1 for box in caption)


def test_long_labels_are_not_cut_off(tmp_path):
    fig, ax = plt.subplots()
    ax.barh(["A country with a really long name", "B"], [1, 2])
    ax.set_xticks([0, 2], ["0", "a very long label at the edge"])
    quicksave(fig, tmp_path / "chart.png")
    box = fig.axes[0].get_tightbbox()
    assert box.x0 >= 0 and box.x1 <= fig.bbox.width + 1


def test_facets_share_one_legend(tmp_path):
    fig = line_chart(3)
    quicksave(fig, tmp_path / "chart.png")
    assert [text.get_text() for text in fig.legends[0].get_texts()] == ["Wind", "Solar"]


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


def test_constrained_layout_is_refused(tmp_path):
    fig, _ = plt.subplots(layout="constrained")
    with pytest.raises(ValueError, match="constrained"):
        quicksave(fig, tmp_path / "chart.png")


@pytest.mark.parametrize("extension", ["pdf", "svg"])
def test_vector_formats(tmp_path, extension):
    quicksave(line_chart(), tmp_path / f"chart.{extension}", **TEXTS)
    assert (tmp_path / f"chart.{extension}").stat().st_size > 1000
