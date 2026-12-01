# Unchartable

A Python charting library with shared layout and interchangeable SVG and Pillow
renderers, composed with **pyiv**.

The first implementation supports grouped, stacked, and percentage-share bars;
line, area, and scatter charts; numeric X coordinates; titles, axis labels,
legends, and custom skins. SVG uses the core font and shaping dependencies; PNG uses the Pillow extra.
This is an early development version, not yet published on PyPI.

## Install from this checkout

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
./run_checks.sh
```

For SVG-only use, install `-e .`; for PNG, install `-e '.[pillow]'`.

## Chart workbench

Axes/scales, mixed plots, stacked/share areas, scientific panels, heatmaps,
waveforms, spectra, density histograms, bubble sizes, pies and rings are available.
Compose them with grids, measured text, embedded PNGs and vector paths.

```sh
python examples/render_chart_workbench.py
```

See [the usage guide](docs/guides/chart-workbench.md) for runnable recipes and limits.

## Directed audio graphs

Explicit ports, obstacle-aware directed routing, six monochrome connection styles,
and 53 original Submediant schematic symbols work in SVG and PNG.
Run `python examples/render_audio_graphs.py` for recording/synthesis examples.
Run `python examples/render_audio_display.py` for a chart and stereo level meter
inside a desktop mockup in both SVG and PNG.
See [audio graphs and the Submediant adapter](docs/guides/audio-graphs.md).

## Static chart windows

Compose charts with `Figure`, `Window`, `Desktop`, `Column`, and `TerminalView`. Neutral and
Aqua-inspired skins render through SVG or transparent Pillow PNG.
Run `python examples/render_windows.py` for the gallery.
See [static widgets](docs/architecture/static-widgets.md) for usage and limits.

## Use

```python
from pathlib import Path
from unchartable import Chart, Series, create_chart_service, PillowChartConfig

chart = Chart(
    categories=('Q1', 'Q2', 'Q3'),
    series=(Series('Revenue', (12, 18, 15)), Series('Costs', (8, 10, 9))),
    title='Quarterly comparison', y_label='USD thousands',
)
Path('comparison.svg').write_bytes(create_chart_service().render(chart).data)
Path('comparison.png').write_bytes(
    create_chart_service(PillowChartConfig).render(chart).data
)
```

For a generated gallery: `python examples/render_gallery.py` writes into `build/`.
Build distributions with `python -m build --outdir build/dist`.
Before a public PyPI upload, choose and add a license and review the package
metadata; a successful local build does not establish publishing rights.

- [Architecture and extension hooks](docs/architecture/charting-library.md)
- [Socials migration status and limitations](docs/architecture/socials-migration.md)
- [Requirements](docs/requirements/README.md)
- [Agent guide](AGENTS.md)

The original `chart.py` and `svg.py` remain historical reference only. They are
excluded from the installed package; their API is not a compatibility contract.

## Fonts and dependency management

Dependencies live in `pyproject.toml`; setuptools builds the package and pip
installs it. Poetry and requirements.txt are not used. `fontpkg==0.2.2`,
`fontpkg-inter==4.1.post1` and `fontpkg-roboto-mono==3.1` supply pinned font
assets within the Python environment, without system-wide installation or
runtime downloads. Font wheels carry their own licences. Pillow uses Inter
for proportional text and Roboto Mono for terminals. Override
`ChartConfig.get_font_provider_class()` for a custom provider.
SVG exports text as self-contained vector paths. Both backends use shared
HarfBuzz shaping and fontTools outlines; Pillow rasterises those outlines with
aggdraw. No viewer fonts or font downloads are needed at render time.
Run `python examples/compare_renderers.py` with the dev extra installed to create
a side-by-side PNG from Pillow and independently rasterised SVG.
