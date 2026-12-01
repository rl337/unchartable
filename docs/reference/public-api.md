# Public Python API

Requires Python 3.11 or later. Install the source with:

```sh
python -m pip install "git+https://github.com/rl337/unchartable.git"
```

For PNG support:

```sh
python -m pip install "unchartable[pillow] @ git+https://github.com/rl337/unchartable.git"
```

## Render and save

```python
from pathlib import Path
from unchartable import Chart, Series, render

chart = Chart(('Q1', 'Q2', 'Q3'), (Series('Orders', (12, 18, 15)),),
              title='Quarterly orders', y_label='Orders')
image = render(chart)
Path('build').mkdir(exist_ok=True)
Path('build/orders.svg').write_bytes(image.data)
```

`render(value, *, config=ChartConfig)` is the recommended entry point. It returns
`RenderedChart(data: bytes, media_type: str)`. Rendering never saves a file or
chooses its encoding from a filename. For PNG, import `PillowChartConfig` and
use `render(chart, config=PillowChartConfig)`; save the result as `.png`.

## Supported application-facing surface

| Layer | Recommended imports | Contract |
|---|---|---|
| Render | `render`, `RenderedChart` | Image bytes and MIME type |
| Cartesian data | `Chart`, `Series`, `ChartKind`, `BarMode` | Bar, line, area, scatter and their supported modes |
| Axes | `Axis`, `Scale`, `Annotation` | Numeric/date coordinates, ticks, domains and callouts |
| Radial | `PieChart`, `DoughnutChart`, `RingChart` | Nonnegative parts of a whole; helpers return RingChart |
| Scientific | `Heatmap`, `ColorScale`, `PanelChart`, `waveform`, `spectrum`, `density`, `LevelMeter` | Matrix, aligned panels, supplied signals and observations |
| Graphs | `DirectedGraph`, `GraphNode`, `GraphPort`, `GraphEdge`, `SchematicSymbols` | Explicit topology and symbolic node appearance |
| Composition | `Figure`, `ChartView`, `Grid`, `Window` | Canvas, Cartesian adapter and component layouts |
| Styling | `Skin`, `WidgetSkin`, `AquaSkin`, `ConnectionSkin`, `FuseConnectionSkin`, `QuarterInchCableSkin` | Palette/chrome and routed connection appearance |
| Advanced configuration | `ChartConfig`, `PillowChartConfig` | pyiv composition roots and replacement hooks |
| Reusable services | `create_chart_service`, `create_figure_service`, `ChartService`, `FigureService` | Reuse configured layout and rendering across many outputs |

This is the recommended application-facing surface for the current 0.1 series,
not a promise of a frozen 1.0 API. Existing lower-level primitives, additional
layout widgets and compatibility exports remain available; this documentation
change does not remove or rename them. Prefer the documented entry points for
new integrations. Module helpers not documented here are implementation details.

## Charts, components and figures

`Chart` holds Cartesian data and has its own width/height (960 × 540 by default).
Other chart objects are components: `render(component)` wraps one in a default
1280 × 800 `Figure`. `PieChart` and `DoughnutChart` are factory functions returning
`RingChart`, not separate runtime classes.

Use an explicit `Figure` when size, padding, background or composition matters:

```python
from pathlib import Path
from unchartable import Figure, Heatmap, render

chart = Heatmap(('Low', 'High'), ('A', 'B'), ((1, 3), (2, None)),
                title='Band energy', show_values=True)
figure = Figure(chart, width=1000, height=700, background='#ffffff')
Path('build').mkdir(exist_ok=True)
Path('build/heatmap.svg').write_bytes(render(figure).data)
```

To embed a Cartesian chart, use `Figure(ChartView(chart))`. Layout remeasures the
chart to fit its viewport instead of stretching an existing image. PanelChart
contains Cartesian charts; use Grid for different families side by side.

## Customisation without changing models

```python
from unchartable import ChartConfig, AquaSkin, render

class ReportConfig(ChartConfig):
    def get_widget_skin(self):
        return AquaSkin()

image = render(figure, config=ReportConfig)
```

Pass a Config class, not an instance. For custom PNG output, subclass
`PillowChartConfig`. `get_widget_skin()` applies across charts and components;
its `chart_skin()` supplies chart colours. `get_skin()` customises bare
Cartesian charts only. `get_connection_skin()` changes diagram edge appearance.
Advanced hooks replace fonts, renderer or layout classes; overridden
`configure()` methods must call `super().configure()`.

For bulk rendering, create a service once. `create_chart_service().render(chart)`
accepts Chart. `create_figure_service().render(figure)` accepts Figure. Their
`layout()` methods return the resolved Scene without serialising it. Models and
components never construct an injector themselves.

## Discover and validate

```sh
python -m pydoc unchartable.render
python -m pydoc unchartable.Chart
python -m pydoc unchartable.Heatmap
python -m doctest docs/reference/charts/heatmap.rst
./run_checks.sh
python scripts/build_site.py
```

The generated `build/site/api.html` index and per-chart pages include source
signatures, docstrings and executable recipes. Every gallery example has an
independent `.rst` recipe under `docs/reference/charts/`, a downloadable Python
script, and an image generated from that exact recipe. Repository checks execute
both the docstrings and the recipes. PNG examples require the development extra.

## Complete exported surface

The generated API index now covers every generic top-level export, including
weighted and measured layouts, text/image/path components, static desktops,
node shapes and graph-layout extension points. These advanced objects are
separate from the simple `render()` entry path but have executable pydoc examples.
Coverage checks reject a new generic export without a reference entry.

`unchartable.compat` contains application-specific services/converters; root
aliases are retained for existing callers. New callers should use the core data
models. Named palettes belong to `widget_skin`, with `palette_skin(name)` as the
public helper and `PaletteSkin` for explicit palette data. The public gallery
uses these generic APIs and does not import compatibility modules.
