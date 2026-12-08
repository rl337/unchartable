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
| Skin packs | `SkinPackConfig`, `PackManifest`, `SkinPack`, `SkinPackError`, `validate_skin_pack`, `load_skin_pack`, `bake_svg_skin_pack` | SVG Skin Pack v1 (chrome / flowchart / glyph bake; fail-fast validate/load) |
| Advanced configuration | `ChartConfig`, `PillowChartConfig` | pyiv composition roots and replacement hooks |
| Reusable services | `create_chart_service`, `create_figure_service`, `ChartService`, `FigureService` | Reuse configured layout and rendering across many outputs |

This is the recommended application-facing surface for the current 0.1 series,
not a promise of a frozen 1.0 API. Existing lower-level primitives, additional
layout widgets remain available; this documentation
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

## SVG Skin Pack v1

Bake, validate, and load portable chrome packs. Non-conformant packs cannot be
used — `validate_skin_pack` / `load_skin_pack` raise `SkinPackError`. Window and
Button chrome come from `ChartConfig.get_skin_pack()` (packaged `neutral` /
`aqua` by default). Packaged demos also include `flowchart-basic`,
`bubble-trouble` (desktop/instruments and bubble terrain). BiscuitBox artwork is
not bundled in this release. Python instantiate places authored SVG symbols
(supported subset; see requirements); `RenderSession.metadata()['skin_pack']`
carries manifest + resource hashes. A failing configured pack fails
`FigureService` construction. `WidgetSkin.window_chrome` / `button` are removed.
Browser hosts use `js/svg-skin-pack/loader.js`. Requirements:
[svg-skin-pack](../requirements/svg-skin-pack.md).

```python
from pathlib import Path
from unchartable import SkinPackConfig, bake_svg_skin_pack, load_skin_pack, render, Window, TextBlock

manifest = bake_svg_skin_pack(
    SkinPackConfig(id='neutral', surface='#edf1f7', ink='#253048', accent='#4459b8'),
    Path('build/skins/neutral'),
)
# Optional: families=('chrome','flowchart') | profile='june-bubble-trouble'
# | profile='biscuitbox-desktop-v1'
pack = load_skin_pack(Path('build/skins/neutral'))
assert pack.manifest.id == manifest.id
assert render(Window('Report', TextBlock('Ready'))).media_type == 'image/svg+xml'
```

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

Application-specific compatibility exports and Config hooks are removed from
current source for planned 0.4.0; published 0.3.0 is unchanged. See the
[removed surface and replacements](../guides/native-api-migration.md).
Named palettes belong to `widget_skin`, with `palette_skin(name)` and `PaletteSkin`
as the public styling APIs. The gallery uses native APIs throughout.


## Validated scenes and portable text

`Scene`, `Text`, `Group`, `Rectangle`, `Circle`, `Polyline`, `Path` and `SceneImage`
are public resolved geometry. `render(scene)` validates then encodes;
`create_scene_service(config)` returns a reusable service with `layout`, `render`
and Pillow-only `render_rgba`. Layout performs no encoding or filesystem writes.
Scene APIs remain experimental 0.x contracts. Unknown primitives and properties
fail; they are never silently omitted.

`SceneLimits` bounds canvas/image dimensions, total decoded image pixels, embedded
bytes, nodes, path commands, text and nesting. PNG validation checks chunk CRCs
and compressed scanlines; interlaced PNG is explicitly unsupported. Error messages
identify a scene item/property, or a resolved adapter node ID/property. Scenes
accept hex RGB/RGBA and basic named colours; use hex for portable custom colours.
Snapshots always override the base document, not the preceding snapshot.

`TextLayout.shape(text, size, family, weight=400, style='normal')` returns a
`TextRun` with `advance_width`, `ink_bounds`, `ascent`, `descent`, `line_gap` and
`line_height`. Bounds use baseline origin and positive Y downward. Empty/space-only
runs have no ink (`None`); whitespace still advances. Newlines are rejected:
shape each line and explicitly space baselines. `Text` positions its ink top;
use the baseline-relative bounds to calculate other alignment choices.

`FontProvider.resolve(family, weight, style)` selects real files and variable
weight coordinates without simulated bold/italic. Override it for supplied fonts
such as IBM Plex; regular-only legacy `path()` overrides continue to work.
Unknown families or unavailable styles fail. Measurement and both renderers use
the same shaping pipeline. Horizontal compression remains unsupported by the
resolved-node adapter and is distinct from wrapping and clipping.

## Larger and self-explaining figures

Numeric/date observations may share X coordinates and labels. Their identity is
sequence position; supplied equal-X order and missing-line breaks are preserved.
The core chart limit is 5000 observations and 24 series; the row adapter retains
its independent 60-category bar limit and six-series limit. Categorical labels
remain unique and still must physically fit. Rendering does not downsample.

`CategoryShareRings` shows each category against one common denominator with a
muted remainder. `RingChart` retains independently normalised dataset rings;
a zero cutout fills the innermost ring. Thin/unreadable rings fail explicitly.

`FigureAnnotation` describes notes, legends, quantitative colour scales and
bubble-area keys. `AnnotatedFigure` uses the existing measured composer with
left/right explanations and fixed allocated size. The row adapter also supports
`figure_annotations` and compact height. Both reject overflow without hiding text.
Fonts and skin colours remain configured through the usual hooks.

`GaussianScatter` provides density/circles/both modes, displayed-axis bandwidth,
log/reversed transforms, group highlights and bubble areas. `gaussian_grid` exposes
the deterministic numerical result (row-major, Y downward). The default 160×120
grid evaluates cell centres within the bounded three-bandwidth neighbourhood,
normalised to peak one. Bandwidth is .02–.18 of each axis; limits are 5000 points
and 160×120 cells. Selection never changes density inputs or maximum bubble size.
Exported figures include density definitions and keys. The existing `density()`
helper remains a count histogram. Runtime scales with the grid neighbourhood per
point; see `scripts/benchmark_observations.py` for reproducible time/memory checks.

## Digital readouts and resolved indicators

`SevenSegmentDisplay(text, suffix='', digit_height=80, thickness=6, spacing=8)`
measures its intrinsic content; it never stretches to fill a panel. It supports
digits, signs, spaces, colon and decimal point, plus a separately shaped suffix.
Colours default to the injected skin; lit/unlit colours can be supplied explicitly.
Unsupported characters and insufficient viewports raise `ValueError`.

`ScreenPointer(size=32, scale=1)` and `ScreenCaret(height=24, thickness=2, scale=1)`
provide `hotspot`, `bounds(x,y)` and `geometry(skin,x,y)`. Coordinates name the
pointer tip or caret top-centre; scale applies around that anchor. Both are also
components. The resolved-node adapter accepts `pointer` and `caret` with position,
scale and opacity. Motion, focus, blinking and time remain application state.

## Typed diagrams

`TypedDiagram` composes `DiagramNode`, `DiagramEdge`, `DiagramGroup` and
`DiagramRegion` through shared measured geometry and obstacle-aware routing.
Document kinds are `class`, `injection`, `signal` and `flow`. Class/interface/
provider cards have fields, methods, abstract state, scope and qualifier.
Relationships are validated against endpoint roles. Inheritance/implementation
triangles touch their target; composition diamonds touch the source owner.
Binding is a configuration relationship, not ownership. Relationship captions
and distinct markers/dashes keep the meanings explicit.

Flow shapes include process, decision, terminator, input and subroutine. Signal
stages may select one of those appearances independently of semantic role. Each
terminal display must have one incoming observation and no outgoing edge.
Automatic placement reverses hierarchy ordering without reversing semantic
arrows; cyclic graphs require explicit positions on every node.

Use up to 40 nodes, 100 edges and 12 flat groups, or 2–6 exhaustive regions.
Groups fit measured member bounds; unrelated enclosed nodes and overlapping
groups fail. Regions use paired grid cells or radial sectors; rotated labels
are converted to portable outlines and participate in clearance checks. Large
labels or dense radial regions may require a larger figure or paired layout.
Node, group and edge label collisions fail explicitly rather than hiding text.
The scene and diagram APIs remain experimental 0.x interfaces.

## Literal code figures

`CodeFigure` preserves literal characters, LF newlines, blank lines and tab stops
on a measured monospace grid. The initial cell contract accepts printable ASCII
and Latin-1, excluding soft hyphen. Wide, combining, control and unsupported font
glyphs fail explicitly. Source limits are 40,000 characters and 800 lines.

`TokenSpan(start,end,role)` uses half-open Python character offsets in the supplied
source. Roles are text, comment, keyword, string, number, entity and punctuation.
Tokens never replace source text. `syntax_spans(source, language)` optionally uses
Pygments (`pip install 'unchartable[syntax]'`), tokenizing the entire document
before wrapping or splitting columns so multiline state survives column breaks.
Pass LF-normalised source to both tokenizer and component.

Columns read down then across; optional line numbers remain consecutive. Visual
wraps show `>` in a separate gutter. Independent line bars and range underlines
provide emphasis without replacing syntax colours. Every text colour is adjusted
to at least 4.5:1 against the selected canvas. `render(CodeFigure(...))` defaults
to full width and content-fitted height; explicit `Figure` dimensions are honoured
and overflow raises an error. The optional title occupies a small heading row.

## Reusable rendering and invalidation

`create_render_session(config)` returns a caller-owned `RenderSession` sharing
injected chart, figure, scene, snapshot, renderer and typography services. Use
`layout`, `render`, `render_rgba` or `snapshot(document,state=...,raw=False)`.
Each snapshot overrides the base document independently. Raw frames remain fresh
caller-owned straight-alpha Pillow images; cached geometry never shares pixels.

`RenderCacheOptions(max_layouts=32)` bounds the resolved-layout LRU (0–256; zero
disables it). Mutable/custom inputs bypass layout caching. Shape caches hold at
most 512 runs per text service; shared face and font-digest caches hold 16 and 32
entries. Font path/stat identities, text, size, styles, dimensions, input values,
backend options, skins and graph options determine reuse. `invalidate()` explicitly
clears session layouts and typography/digest caches. Call it after changes to
custom providers or extension policies not represented by their configuration.
Services are not thread-safe; use one per worker.

`metadata()` reports package/backend versions, renderer options, provider identity,
font SHA-256 digests, styling/layout configuration, and the active skin pack
manifest plus referenced-resource content hashes. External caches should
combine this metadata with the complete input document, dimensions and snapshot.
Custom renderer/provider extensions should expose stable serialisable configuration
and invalidate after changes. No rendered-frame cache or animation model is added;
use fixed `Axis(Scale(domain=...))` domains for changing chart observations.

Run `python scripts/benchmark_render_session.py` in the activated environment.
It writes `build/benchmarks/render-session.json` with environment details and five
cold/warm samples for fixed scenes, changing text, changing series and repeated
base→changed→base snapshots, including traced peak memory. Cold samples include
service construction and explicitly cleared font caches. Times are observations,
not a performance guarantee or release speedup threshold.

Custom font providers expose `identity()` with stable serialisable selection
configuration. The default implementation serialises instance fields; providers
holding runtime objects/caches override it. Previously shaped font selections
are included in metadata (up to 512). Before the first render of custom roles,
use `metadata(font_selections=(('custom-role', 400, 'normal'),))` to include their
resolved file digests in an external cache key. Include every role/style used by
the input; provider configuration alone does not fingerprint file contents.

Scene resource budgets apply to caller-supplied `Scene` values and resolved
snapshot documents. High-level Chart/Figure/Component inputs retain the same
model and layout limits in a session as in `render()`, including code figures
whose generated geometry exceeds the raw-scene node budget. Components remain
responsible for their own validation; sessions do not silently reduce source
limits or discard glyphs.

## External desktop and instrument packs

`SkinSymbol`, `NumericValue`, `NumericWidget`, `ChoiceValue`, `SkinControl`,
`SkinPanel`, `bake_desktop_skin_pack`, `export_skin_pack` and `browser_loader_root`
provide pack-authored components and distributable assets. See the
[complete example and migration limits](../guides/external-desktop-skins.md).
