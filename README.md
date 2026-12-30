## Using colormaps

To use CREA color palettes, for example the goodbad colors, in your python code:

    from crea_graphics.colors import goodbad

`goodbad` is a matplotlib.colors.ListedColormap object, and can be passed to the cmap argument when making figures.

For continuous colormap, to use with raster image:

      from crea_graphics.colors import goodbad_cont

`goodbad_cont` is a matplotlib.colors.LinearSegmentedColormap object, which also can be passed to the cmap argument. For example:

      plt.pcolormesh(..., cmap=goodbad_cont)

## CREA chart style

`crea_graphics.style` is a matplotlib version of the R chart style in [rcrea](https://github.com/energyandcleanair/rcrea)
(`theme_crea_new` and `quicksave`). The Source Sans 3 font and the CREA logo are included.

    import matplotlib.pyplot as plt
    from crea_graphics.style import CREA_COLORS, crea_theme, quicksave

    with crea_theme():  # only charts made in this block get the style
        fig, ax = plt.subplots()
        ax.plot(years, wind, label="Wind")
        ax.plot(years, coal, label="Coal", color=CREA_COLORS["Dark gray"])
        ax.set_ylabel("TWh")

    quicksave(
        fig,
        "generation.png",
        title="Wind overtakes coal",
        subtitle="Power generation, TWh per year",
        caption="Source: CREA analysis",
    )

Labelled series get one shared legend at the bottom.

- Facets: use `plt.subplots(2, 3, sharex=True, sharey=True)` and `ax.set_title()`.
- `imshow` and `twinx`: call `ax.grid(False)` on the image or the second axis, or its grid is drawn on top.
- pandas: pass `legend=False` to `df.plot()`, or its own legend is kept.
- Dollar signs: write `r"US\$5 vs US\$10"`, because matplotlib reads the text between two `$` signs as a formula.
