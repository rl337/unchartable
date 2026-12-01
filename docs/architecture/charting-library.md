# Library architecture

`Chart` and `Series` own validated inputs. `ChartLayout` maps inputs to immutable
`Scene` primitives (rectangles, polylines/polygons, circles, and positioned text).
`ChartService` composes layout and serialization. Renderers consume geometry and
never recalculate domains or chart semantics.

`ChartConfig` registers the SVG renderer, layout, skin, and service through pyiv.
`PillowChartConfig` overrides renderer selection and registers `PillowOptions`.
`create_chart_service()` creates a local injector; direct
`get_injector(MyConfig).inject(ChartService)` is equivalent.

Subclass Config and override `get_renderer_class()`, `get_layout_class()`, or
`get_skin()`. For raster configuration override `get_pillow_options()`; font path
and supersampling belong to that options type. If overriding `configure()`, call
`super().configure()`. There is no global service registry.

A custom renderer subclasses `Renderer`, implements `measure_text()` and
`render(Scene)`, and returns `RenderedChart(data, media_type)`. Filesystem output
belongs to the caller. Pillow imports are lazy so SVG-only installations work.

Both backends serialize the same Scene and share font metrics, HarfBuzz shaping
and fontTools glyph outlines through TextLayout. SVG contains self-contained
paths; Pillow rasterises the same outlines through aggdraw. Raster antialiasing
can differ. Override the shared FontProvider through Config to replace fonts in
both backends. Unsupported glyphs fail explicitly; there is no silent fallback.

Missing observations break line/area paths and are omitted in scatter. Bars reject
missing values. Grouped bars have separate slots; signed stacks accumulate positive
and negative values independently. Percentage bars reject negatives and zero totals.
Area series overlay by default and support explicit stacked/share modes. Numeric X coordinates must increase for
line/area, while scatter allows arbitrary order and repeated coordinates.

Layout fails with an actionable error when captions, tick labels, or legends will
not fit. It does not silently shorten text or shrink fonts. Category axes are
intentionally bounded by label space; dense scientific plots should use numeric X.

Axis and Scale own domain, direction and tick policy. Series.kind enables mixed
layers on shared axes. PanelChart measures aligned plot margins before arranging
its child charts. Heatmap and radial charts implement Component and consume the
same skin and renderer context. PNG Image and cubic/quadratic Path primitives
extend the Scene without introducing chart semantics into either backend.
See the [workbench guide](../guides/chart-workbench.md) for public APIs and limits.
