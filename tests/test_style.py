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
