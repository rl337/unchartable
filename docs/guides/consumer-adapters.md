# Using Unchartable from existing projects

The installed package is `unchartable`. These adapters live entirely in this
repository. They accept existing consumer inputs; none installs a server, edits
another repository, runs audio, evaluates a timeline, or encodes video.

Install this checkout into a consumer's environment with
`python -m pip install -e '/path/to/uncharted[pillow]'` (the directory may retain
the old name). SVG-only consumers can omit `[pillow]`. Python 3.11+ is required;
Submediant's advertised Python 3.10 minimum is therefore not sufficient for this
optional rendering integration. No public release is required for local use.

All services use pyiv and the existing `ChartConfig`/`PillowChartConfig` hooks.
Choose a backend once and reuse the injected service. Results have `data: bytes`
and `media_type`. To inspect dimensions/geometry, use the adapter's `layout()`
method (or `FigureService.layout` for Submediant).

## Socials rows, settings and palettes

```python
from pyiv import get_injector
from unchartable import PillowChartConfig, SocialsChartService

renderer = get_injector(PillowChartConfig).inject(SocialsChartService)
result = renderer.render(
    {"headers": ["Quarter", "Sales"], "rows": [["Q1", "12"], ["Q2", "18"]]},
    {"type": "bar", "mode": "grouped", "x": "Quarter", "series": ["Sales"],
     "title": "Quarterly sales", "ylabel": "Thousands", "skin": "dusk"},
)
```

`socials_chart(data, settings)` also returns a regular `Chart` or `RingChart`
for composition. The input is the `{headers, rows}` returned by Socials'
`parseCSV`; optional `numeric` metadata is not required. Numeric strings and
empty cells retain their meaning. Numeric/date lines are sorted by X as in
Studio, and missing line samples break paths. The adapter does not modify inputs.

Supported: grouped/signed stacked/share bars, line/area charts, numeric and ISO
date X, log/reversed axes where meaningful, scatter/bubble charts, pie/doughnut
and dataset rings. Bars retain Studio's 60-category bound. Other chart inputs
support up to 5000 observations without implicit downsampling.
Duplicate categorical labels fail rather than being silently aggregated. Numeric/date
coordinates may repeat; stable input order among equal coordinates and missing
samples are preserved. Observation identity is its sequence position, not its label.

The settings names match Studio (`x`, `y`, `series`, `size`, `xkind`, `xlog`,
`ylog`, `reverseX`, `reverseY`, `cutout`, `ratio`, `annotations`, `compact`).
Title, subtitle and source are measured and wrapped into left/right or top
captions. Compact sizing reserves readable chart space rather than shrinking
the finished figure. Output dimensions and glyph geometry are Unchartable's;
this is data/settings compatibility, not pixel-identical browser output.

`socials_skin()` accepts `skittles`, `benthic`, `watercolor`, `dusk`, or resolved
`canvas`, `text`, `grid`, and `series` tokens from Studio. Those palettes also
work in `ChartConfig.get_widget_skin()`. CSS font stacks are not executed;
the injected font provider determines portable text in SVG and PNG.

Gaussian density, highlighted scatter groups and category-share rings are supported.
Scatter modes are bubbles, density and both; groupColumn/highlightGroups select
existing groups without changing density. Bandwidth is .02–.18 of each displayed
axis; the grid is 160×120 and peak-normalised. Category rings share a common
dataset total; dataset rings normalise separately and can have a zero cutout.
The browser editor, CSV parser and text/software-diagram families are not
reimplemented here. A Python import cannot replace a browser JavaScript import;
Socials will still need a bridge when its host is migrated.

## Socials scientific panels

```python
from unchartable import SocialsPanelService

panels = get_injector(PillowChartConfig).inject(SocialsPanelService)
result = panels.render(existing_panel_document, {
    "title": "Measured comparison", "skin": "benthic", "bandPalette": "roy-g-biv",
})
```

`socials_panels()` validates `studio.panels` version 1 documents. Line, share-bin
and heatmap panels preserve explicit X samples and bin edges, null masks,
declared Y domains, units, shared marker positions, series identity/order and
two/three-stop named heatmap scales. Diverging domains must be symmetric; values
outside heatmap domains clamp with endpoint labels. Percentage bins must be
entirely absent or total 100; they are never renormalized. Heatmap rows are
ordered bottom to top. Legends, missing-data meaning and marker definitions
appear in the figure. Side captions are required to keep axes aligned.
Isolated line samples bordering missing intervals remain visible as points.

## Submediant validated objects

```python
from unchartable import SubmediantDiagramService

diagrams = get_injector(PillowChartConfig).inject(SubmediantDiagramService)
studio_png = diagrams.studio(validated_studio_definition)
component_png = diagrams.component(component_definition, width=1280, height=800)
```

These methods delegate to `studio_graph()` and `component_graph()` with the
existing adapter options. They retain actual exposed ports, routes, microphone
arrivals and master outputs, and use the original schematic glyphs. They never
load or execute DSP. Defaults are 1900×1450 for a studio and 1280×800 for a
component; insufficient space raises instead of changing the topology.

For an existing `ExcerptPalette`, return `submediant_skin(palette)` from
`get_widget_skin()`. Background/panel/ink/edge/source colors then coordinate
charts, widgets, schematics and connection skins. This converts the palette;
it does not reproduce the legacy material textures or animated equipment faces.
Nested exposure/coverage records, proximity hints and retained-data movie boards
remain outside this static routing adapter's contract.

## NeoStudio resolved screen geometry

```python
from unchartable import NeoStudioSceneService

screens = get_injector(PillowChartConfig).inject(NeoStudioSceneService)
result = screens.render(resolved_scene, state={
    "app.terminal.output": {"text": "Hello from the existing simulator"},
})
```

The scene contract is `{canvas: {width, height}, nodes: [...]}`, matching the
simulator's resolved generic tree. Supported nodes: groups, rounded rectangles,
circles, lines, SVG path data, embedded PNGs and text. Translation, visibility,
opacity, clipping, viewport scrolling/scrollbars, text wrapping and terminal
auto-scroll are preserved. Stable IDs are validated; unknown state targets fail.
Nodes keep their authored coordinates; the adapter does not reflow a desktop.

`state` is the host's evaluated node-property map, not timeline events. An
omitted map draws initial node properties. NeoStudio retains event evaluation,
pointer gestures, application commands, clocking and video composition. Pointer
geometry may be supplied as ordinary resolved nodes. Real font weights/styles use explicit font-provider selection. `max_width` now compresses glyph advances horizontally without changing height or
expanding short text. Each explicit newline is fitted separately. Positive finite
widths are supported in snapshot overrides; combining wrapping and fitting is
rejected. Clipping remains a separate operation. Unknown properties fail explicitly.
`NeoStudioSceneService.capabilities()` lists recognised node properties; the text
`capabilities` field is retained application metadata, not a drawing instruction.

Use `FontProvider.path()` to supply NeoStudio's original UI/mono fonts and
`fallback_paths()` for an explicit ordered symbol-font fallback. Default fonts
are still packaged Inter and Roboto Mono. There is no implicit system-font
search. A font used for generation must be supplied by the host; it need not
exist on the SVG viewer because all glyphs are outlined. The larger Mac mock
requires UI glyphs absent even from its IBM Plex fonts; a configured symbol
fallback is necessary. No font binaries were added to this repository.

## Evidence and boundaries

Run `python examples/render_consumer_adapters.py` to generate SVG/PNG examples
under `build/consumers`. The bundled fixtures contain a projection of the actual
Submediant ensemble (12 devices, 23 routes, plus master node/two output edges),
NeoStudio's Linux terminal and Mac mock node trees, and synthetic scientific
panels with masks and non-midpoint samples. Fixture provenance is recorded
alongside them. Tests do not depend on sibling checkouts or run audio/video.

The Linux screen is covered with packaged fonts. The Mac mock was additionally
rendered locally with its source IBM Plex fonts and an explicitly selected
Apple Symbols fallback; that proof does not establish cross-platform font
availability or font redistribution rights. Authored mock coordinates can
still overlap text; the adapter preserves those coordinates.

These are importable replacement boundaries for supported inputs. Complete
consumer migration, browser pixel parity, all OS behaviors, and all existing
Submediant visualization families are not claimed.

## Raster alpha and caller-owned images

The Pillow backend returns straight (unassociated) 8-bit RGBA: antialiasing
coverage is in alpha, not multiplied into RGB. RGB at zero alpha is unspecified.
Shapes are composited source-over; group opacity applies to the composed group.
The resolved screen adapter retains its documented per-operation inherited
opacity semantics. PNG output and in-memory output use identical drawing code.

Advanced integrations can reuse the injected renderer and obtain a new Pillow
image without encoding PNG first:

```python
from pyiv import get_injector
from unchartable import PillowChartConfig
from unchartable.renderers.base import Renderer
from unchartable.scene import Scene, Text

renderer = get_injector(PillowChartConfig).inject(Renderer)
scene = Scene(300, 100, (Text(20, 20, "Hello gyp", "#ff0000", 40),))
image = renderer.render_rgba(scene)
assert image.mode == "RGBA" and image.size == (300, 100)
packed_rgba = image.tobytes()  # row-major RGBA; row stride = width * 4 bytes
```

The caller owns the mutable image. No pixel buffers are shared with later renders.
This is a Pillow-specific capability; an SVG renderer does not return raster
pixels. Use `create_scene_service(PillowChartConfig).render_rgba(scene)` for the public
validated path. `layout(scene)` validates without encoding; SVG configurations
reject raw raster output explicitly.

### Scatter model compatibility

Scatter adapter modes, including ordinary bubbles, now return
`GaussianScatter`. Render it through the same public rendering/composition API.
The `x_values` compatibility property remains available; callers relying on
`isinstance(result, Chart)` should accept the new model. Highlight selection
preserves circle geometry and the shared area key.

### Typed documents and resolved indicators

`socials_diagram(document)` translates supported `class-model`,
`dependency-injection`, `signal-flow` and `whiteboard` documents. It maps existing
relationship aliases (`inherits`, `implements`, `requires`, `binds`, `provides`,
`audio`) to typed semantic relations and preserves direction. Explicit signal
roles distinguish audio stages from terminal visualizations. Node `x`/`y` may be
supplied together for all nodes; otherwise shared layout selects positions.

Flat `groups` or exhaustive `regions` are supported. `regionLayout` is currently
a `paired`/`radial` string; browser-specific layout objects are rejected explicitly.
The shared limits are 40 nodes and 100 edges (lower than the browser's 60/120).
Unknown properties and unsupported mixed document kinds fail. This is a supported
translation subset, not a claim of full browser document or pixel compatibility.

The resolved-screen adapter now accepts `pointer` (`size`, `scale`) and `caret`
(`height`, `thickness`, `scale`), with `x`/`y` anchored to the pointer tip or caret
top-centre. Snapshot overrides include size/scale/thickness and retain base-reset
semantics. Use `SevenSegmentDisplay` for content-sized clock/readout geometry;
application time formatting and pointer choreography remain downstream.

Use `create_render_session(PillowChartConfig)` for repeated resolved snapshots
and raw RGBA output. Include `session.metadata()` and complete inputs in external
cache keys, and call `invalidate()` after custom rendering-policy changes.


### Regional diagram translation after 0.2.0

`socials_diagram` preserves the studio's divider interpretation: vertical means
left/right regions; horizontal means above/below. More than two regions default
to radial partitions. Explicit `regionLayout: "paired"` / `"radial"` overrides
that default. `boundaryStyle` defaults to `"paired-dotted"`: paired owner-coloured
dotted dividers, side-aligned headings and dotted group outlines. Select
`"outline"` explicitly for closed solid boundaries. Native `region_orientation`
retains its arrangement interpretation; see the [policy mapping](adoption-followup.md).

The retained `tests/fixtures/consumers/socials-deployment.json` is the actual
nine-node, three-region, two-group deployment document, including all seven edge
labels. Qualification uses that document in SVG and Pillow, not a simplified
containment substitute. This remains unreleased source pending consumer review.
