# Chart-first object model — first proposal

Status: design proposal, not an implemented API. The current Chart/Series API
and rendering backends remain usable. Names below are provisional.

## Design centre

Unchartable provides complete charts out of the box. Reusable composition and
skinning let applications embed these charts in documents, desktops, instrument
panels, and video frames. A normal chart consumer never needs to build a scene.

## Public objects

| Object | Owns | Does not own |
| --- | --- | --- |
| Component | Stable identity, semantic style roles, measurement/layout contract | Application state, backend drawing calls |
| Figure | Output size, background/alpha, root component, default skin | Video encoding or publication |
| Container | Ordered children, padding, layout policy, clipping | Child data interpretation |
| Chart | Title, plots, legends, annotations, explanatory content | Raster/vector serialization |
| CartesianPlot | Axes, layers, shared scale bindings, plot clipping | Page title and page composition |
| RadialPlot | Angular/radial encoding, pie/ring layout | Fake Cartesian axes |
| Axis | Scale reference, label, units, tick and formatting policy | Independent copies of the data domain |
| Scale | Explicit/automatic domain, linear/log/category transform, reversal | Pixel dimensions or font styling |
| DataSeries | Named values, explicit coordinates, missing values, units, identity | Colour or screen positions |
| PlotLayer | Data binding and encoding, e.g. bars, lines, areas, scatter or heatmap | Whole-page layout |
| Legend | Series/scale references and label policy | Separately authored colours that can drift |
| Annotation | Text/marker with data-, plot-, or figure-space anchor | Hidden changes to scales |
| Skin | Semantic colour/type/spacing tokens and component appearance policies | Data normalization, axis domains, application behaviour |
| Scene | Resolved geometry, text runs, images, groups, transforms and clips | Chart semantics |

Component is an interface. Chart, Container, text blocks and application-specific
widgets implement it; PlotLayer is not a general UI component. Layout and painting
services consume these models through typed extension points.

## Chart families and composition

- BarChart, LineChart, AreaChart and ScatterChart are convenient constructors
  for Chart + CartesianPlot + appropriate layers and defaults.
- Mixed plots combine layers explicitly, with explicit scale bindings. Secondary
  axes are opt-in and visible; no silent unit mixing.
- PieChart and RingChart construct a RadialPlot. HeatmapChart constructs a
  CartesianPlot with a heatmap layer and a colour scale/legend.
- PanelChart composes charts or plots, aligning their plot rectangles and sharing
  scales by identity. It does not merely align their outer bounding boxes.
- Stacking/share is a validated data transformation with explicit policy, not a
  renderer option. Missing values, zero denominators, signed stacks and supplied
  percentages retain distinct meanings.

## Layout and rendering services

1. Validate chart inputs and resolve derived series/domains.
2. Resolve inherited skin and explicit component style overrides.
3. Measure text and components against available-size constraints.
4. Arrange components and allocate plot rectangles; resolve scale ranges.
5. Build a Scene with explicit clip groups and drawing order.
6. SVGRenderer or PillowRenderer serializes that Scene.

LayoutContext carries font metrics, resolved style, available bounds and scale
bindings. It is explicit per render, not a global mutable context. A font-metrics
service uses the same font assets as the renderer; unsupported glyphs need a
declared fallback. Geometry can be reused across backends, while identical text
appearance requires matching fonts. Layout errors explain insufficient space;
they never silently shrink labels until unreadable.

Scene supports Group, Path, Rectangle, Circle, TextRun and Image primitives,
with transforms, alpha, clipping and ordered children. Containers may contain
charts; a chart embedded in a window does not become a bitmap until raster output.
Renderers reject unsupported primitives instead of silently omitting them.

## Skins and extension boundary

Skin tokens include surface/background/text, typography roles, categorical
palette, sequential/diverging scales, grid/border emphasis, spacing and radii.
Chart rules preserve meaningful series colours and sufficient text contrast.
Component appearance policies may change window chrome or meter styling without
changing data meaning. Any geometry-affecting appearance participates in measurement.

Window, Desktop, TerminalView and InstrumentPanel implement Component or compose
Container; they use the same text, clipping, layout and skins as charts.
Reusable OS-style visual widgets belong in Unchartable: Window, Desktop,
TerminalView, Menu, Toolbar, Button, TextField, Scrollbar and Cursor. They support
static mockups for blog posts and documentation without depending on NeoStudio.
Their declarative display state includes titles, contents, selected/disabled/focused
states, scroll position and cursor position. They render appearances, not a working
operating system. A Window can contain a chart, terminal, table or other component.

Unchartable owns widget geometry, layout, clipping, chrome and skinnable rendering.
Callers supply displayed content and state. NeoStudio owns scripted interactions,
application simulation, camera/compositing, surface tracking and timeline clocks.
Submediant owns DSP, observation collection, meter semantics and instrument state.
Reusable waveform envelopes and spectrum plots belong in charting; audio analysis
that generates their inputs remains with the caller.

pyiv Config hooks select renderer, font metrics, layout and typed component
presentation services. Application Config subclasses install custom implementations;
domain objects never retrieve services from an injector. No string factory registry.

## Proposed usage (illustrative only)

```python
# Chart-first: a complete chart with sensible defaults.
chart = LineChart(
    series=[DataSeries('Measured', x=seconds, y=amplitudes)],
    x_axis=Axis(label='Time', units='s'),
    y_axis=Axis(label='Amplitude', domain=(-1, 1)),
    title='Recorded waveform',
)
figure = Figure(content=chart, size=(1280, 720), skin=Dusk())

# The same chart embedded in an application-specific component.
desktop = Desktop(children=[Window(title='Signal inspector', content=chart)])
frame = Figure(content=desktop, size=(1920, 1080), skin=Workstation())
```

Video callers provide immutable state for a requested frame. They can retain a
prepared layout with fixed domains/ticks and update values without axis jitter.
Preparation must reject changed labels/data shapes that invalidate measurement.
Unchartable need not own a timeline engine to support deterministic frame rendering.

## Sequence and acceptance

1. Keep current chart convenience API; introduce Figure/Container and migrate
   current chart output through Scene groups and clipping. Prove embedded charts
   render at an offset without losing labels or leaking outside the viewport.
2. Extract Axis/Scale/PlotLayer and real font metrics; improve chart typography,
   ticks, annotation wrapping, palette consistency and RGBA output. Verify shared
   axes and chart geometry numerically, plus review a fixed visual gallery.
3. Add PanelChart/heatmap and explicit-domain reusable frame layout. Demonstrate
   an aligned Submediant diagnostic panel and a transparent NeoStudio overlay.
4. Implement reusable window/terminal widgets in Unchartable, with a standalone
   blog-post mockup containing a chart and terminal. No NeoStudio import or video
   runtime may be required. Extract existing rendering where appropriate once the real NeoStudio virtual-OS
   source has been located and inspected. That source has not yet been audited;
   the earlier NeoStudio inspection covered overlays and synthetic composition.

Acceptance includes standalone and embedded forms of the same chart, signed/zero/
missing data, tiny and large viewports, long and Unicode labels, transparent
compositing, clipping, skin substitutions, stable frame axes and both backends.
Charts remain the primary acceptance suite throughout; OS components do not gate
ordinary chart use or introduce mandatory video/application dependencies.
