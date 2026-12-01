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

Both backends can serialize the same Scene. Layout may use different text metrics
when separately composed: Pillow measures its actual font, while SVG currently
uses a conservative character-width estimate and browser sans-serif fonts.
Exact cross-backend typography is not guaranteed. Use a Pillow font_path for glyph
coverage beyond its bundled default; SVG uses the viewer's font fallback.

Missing observations break line/area paths and are omitted in scatter. Bars reject
missing values. Grouped bars have separate slots; signed stacks accumulate positive
and negative values independently. Percentage bars reject negatives and zero totals.
Area series overlay; they do not yet stack. Numeric X coordinates must increase for
line/area, while scatter allows arbitrary order and repeated coordinates.

Layout fails with an actionable error when captions, tick labels, or legends will
not fit. It does not silently shorten text or shrink fonts. Category axes are
intentionally bounded by label space; dense scientific plots should use numeric X.
