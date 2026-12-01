# Use the chart workbench

Install this checkout with `python -m pip install -e '.[dev]'`, then run
`python examples/render_chart_workbench.py`. It writes four complete examples
in both SVG and PNG under `build/workbench/`: a six-chart workbench, aligned
scientific panels, additional chart families, and a measured report.
All exported SVG text is outlined and uses the same packaged fonts as PNG.

## Axes, domains and mixed plots

```python
from pathlib import Path
from unchartable import (
    Chart, Series, Axis, Scale, Annotation, create_chart_service,
    PillowChartConfig,
)

chart = Chart(
    ('Jan', 'Feb', 'Mar'),
    (Series('Actual', (12, 18, 16)),
     Series('Target', (15, 17, 20), kind='line')),
    title='Actual and target',
    y_axis=Axis(Scale(domain=(0, 25)), label='Units', ticks=(0, 5, 10, 15, 20, 25)),
    annotations=(Annotation(2, 16, 'Below target'),),
)
Path('chart.svg').write_bytes(create_chart_service().render(chart).data)
Path('chart.png').write_bytes(create_chart_service(PillowChartConfig).render(chart).data)
```

`Axis` holds a `Scale`, label, optional explicit ticks and a format string.
`Scale` supports `linear`, `log`, and `date`, an increasing two-element domain,
and `reverse=True`. Explicit domains clip data to the plot; they do not clamp
observations to the nearest boundary. This is useful for stable frame axes.
Numeric `Axis.format` follows Python's format specification; date formatting
uses `strftime`. Dates/datetimes are accepted in `Chart.x_values`, domains and
ticks. Naive datetimes mean UTC, and date labels are formatted in UTC.
Date axes are numeric time axes, so unequal time intervals keep their spacing.

For numeric/date/log X, provide `x_values`; otherwise X is categorical.
Log observations/domains must be positive. Bars and areas use a linear Y scale
because their zero baseline is meaningful. Category X can be reversed.
Very long or overlapping labels raise a layout error; use fewer explicit ticks,
a shorter format, or a larger canvas. Automatic ticks are a basic policy, not a
calendar-aware locator.

A `Series.kind` overrides the enclosing chart kind to mix bars, lines, areas,
and scatter on the same axes. All layers share units and domains; secondary axes
are not implemented. Line/area coordinates must increase. Missing line values
break traces; bar layers require complete observations.

Annotations take data-space X/Y. On categorical X, use a zero-based category
index. Annotation text wraps within `max_width` (default 180 pixels) and is kept
inside the plot. Multiple annotations do not yet avoid each other's boxes.

## Scientific figures

```python
from pyiv import get_injector
from unchartable import (
    Figure, FigureService, ChartConfig, PanelChart, waveform,
)

# Caller supplies samples; no audio engine is imported.
first = waveform([0, .2, 1, -.5, 0], sample_rate=100, title='First take')
second = waveform([0, .1, .8, -.3, 0], sample_rate=100, title='Second take')
figure = Figure(PanelChart((first, second), share_x=True, share_y=True),
                width=1200, height=1000)
result = get_injector(ChartConfig).inject(FigureService).render(figure)
```

`PanelChart` vertically aligns plot rectangles after measuring all tick and
legend columns. It shares X by default; Y sharing is opt-in. Shared scales must
have compatible policies and explicit domains. Shared categorical axes require
identical categories. Percentage and raw-value Y axes cannot be shared.
The individual chart minimum size still applies (320 pixels per dimension).
`Grid` arranges outer viewports; use `PanelChart` when plot alignment matters.

`waveform(samples, sample_rate, max_points=800)` keeps each time bucket's minimum
and maximum in temporal order. This preserves spikes in a compact display;
it is not a reconstruction of omitted samples. `spectrum(frequencies,
magnitudes)` plots supplied analysis results with logarithmic X by default.
No FFT, filtering, decibel conversion or audio analysis is performed here.

`Heatmap(x_labels, y_labels, values)` uses a row-major matrix, first row at the
top, with a colour legend. `None` cells have an explicit missing-data colour.
`show_values=True` adds cell labels if they fit. `ColorScale` supplies low/high
colours, an optional fixed domain and a missing colour. Values outside a fixed
colour domain saturate at the endpoint colours. The current gradient is a
linear RGB interpolation, not a perceptually uniform colour map.

`density(x, y, bins=(12, 8))` returns a heatmap of 2D histogram counts, with bin
centres as labels. All observations are counted, including maximum edges. It is
not kernel density estimation. Use fewer bins if labels cannot fit.

## Additional chart families

- `Chart(kind='area', bar_mode='stacked'|'share')` uses the same validated stack
  calculations as bars. Stacked areas require complete values and each series
  must keep a consistent sign; split sign-changing data into separate series.
  Share areas require nonnegative data with positive totals at every X.
- `Series(sizes=(...))` sets bubble areas in square scene pixels. Radius is
  `sqrt(area / pi)`. Zero-sized bubbles are omitted; negative areas fail.
  `marker_radius=0` hides normal point markers on dense line plots.
- `PieChart(categories, values)` and `DoughnutChart(categories, values, hole=.45)`
  return components. `RingChart(categories, series)` renders concentric datasets,
  ordered from outer to inner, using stable category colours. Each dataset is
  independently normalised. Values must be nonnegative with a positive total.
  These do not represent a hierarchical sunburst.

Wrap ordinary `Chart` objects in `ChartView` when composing them. Heatmaps,
radial charts and panels already implement the component contract.

## Composition

`Grid(children, columns=2, gap=16)` gives every cell the same allocated size,
including the final incomplete row. `Row` and `Column` retain weighted allocation.
All child viewports are clipped.

`MeasuredColumn` asks each child for `measure(context, width)`, then gives it
its preferred height. `TextBlock`, `RichText`, `ImageView`, and `PathView` provide
this method. `Sized(component, height)` adapts a component such as `ChartView`.
Insufficient space raises an error instead of silently shrinking type.

`RichText((Span(...), ...))` supports word wrapping, explicit newlines, and
per-span colour, size and proportional/monospace family. Spans are top-aligned
within each line. Bold/italic, font fallback and bidirectional paragraph layout
remain future work; a styled span boundary is also a shaping boundary.

`ImageView(png_bytes, fit='contain'|'cover'|'stretch')` embeds PNG data. SVG stays
self-contained, though the embedded image is naturally raster content. The
consumer reads files before constructing the component; renderers do no network
fetches. Pillow decodes images only when needed.

`Path` supports absolute `M`, `L`, `C`, `Q`, and `Z` commands with fill/stroke.
`PathView(paths, view_width, view_height)` scales paths uniformly into its assigned
viewport. Radial charts use cubic arcs, so they remain vector output. Stroke
joins/caps and antialiasing can differ slightly between renderers.

## Remaining limits

These are usable initial implementations, not full plotting-suite parity.
Secondary axes, prepared incremental frame updates, perceptual/diverging colour
maps, calendar-aware ticks, annotation collision avoidance and general layout
constraint solving remain outstanding. NeoStudio animation/compositing and
Submediant signal analysis remain outside this package.
