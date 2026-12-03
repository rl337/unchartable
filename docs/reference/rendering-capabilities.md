# Rendering capability inventory

This inventory covers the native rendering families and the visual policies shown in the public gallery. Every linked example has a standalone executable recipe. SVG and Pillow PNG share geometry; text is exported as vector outlines in SVG. All observations are synthetic.

| Capability | Native APIs | Runnable examples |
|---|---|---|
| Cartesian geometry and combinations | `Chart`, `Series`, `ChartKind`, `BarMode` | [bar](charts/bar.rst), [line](charts/line.rst), [area](charts/area.rst), [scatter](charts/scatter.rst), [bar-stacked](charts/bar-stacked.rst), [bar-share](charts/bar-share.rst), [area-stacked](charts/area-stacked.rst), [area-share](charts/area-share.rst), [mixed](charts/mixed.rst), [bubble](charts/bubble.rst) |
| Numeric samples, null gaps, dates, log and reversed axes | `Axis`, `Scale` | [numeric-gaps](charts/numeric-gaps.rst), [date-log-reversed](charts/date-log-reversed.rst), [spectrum](charts/spectrum.rst) |
| Data-coordinate callouts | `Annotation` | [data-callouts](charts/data-callouts.rst) |
| Single-total and per-dataset radial charts | `PieChart`, `DoughnutChart`, `RingChart` | [pie](charts/pie.rst), [doughnut](charts/doughnut.rst), [rings](charts/rings.rst), [rings-zero-cutout](charts/rings-zero-cutout.rst) |
| Common-denominator category shares | `CategoryShareRings` | [category-rings-benthic](charts/category-rings-benthic.rst) |
| Signal, spectrum, histogram density and levels | `waveform`, `spectrum`, `density`, `LevelMeter` | [waveform](charts/waveform.rst), [spectrum](charts/spectrum.rst), [density](charts/density.rst), [meter](charts/meter.rst) |
| Matrices and shared-axis charts | `Heatmap`, `ColorScale`, `PanelChart` | [heatmap](charts/heatmap.rst), [panels](charts/panels.rst) |
| Explicit bins, sample locations, missing masks and supplied shares | `ScientificPanels`, `ScientificPanel`, `PanelSeries`, `PanelScale`, `PanelMarker` | [scientific-explicit-panels](charts/scientific-explicit-panels.rst) |
| Gaussian density and highlighted circles | `GaussianScatter`, `gaussian_grid` | [gaussian-density](charts/gaussian-density.rst), [gaussian-circles](charts/gaussian-circles.rst), [gaussian-both](charts/gaussian-both.rst) |
| Directed ports and all schematic symbols | `DirectedGraph`, `GraphNode`, `GraphPort`, `GraphEdge`, `SchematicSymbols` | [directed](charts/directed.rst), [schematic](charts/schematic.rst), [symbols](charts/symbols.rst) |
| Decorative graph node bodies | `NodeShape`, `BombNodeShape` | [directed](charts/directed.rst), [decorative-nodes](charts/decorative-nodes.rst) |
| Class, injection, signal and flow diagrams | `TypedDiagram`, `DiagramNode`, `DiagramEdge` | [typed-class](charts/typed-class.rst), [typed-injection](charts/typed-injection.rst), [typed-signal](charts/typed-signal.rst), [typed-flow](charts/typed-flow.rst), [typed-implementation](charts/typed-implementation.rst), [typed-dependency](charts/typed-dependency.rst), [typed-association](charts/typed-association.rst), [typed-composition](charts/typed-composition.rst) |
| Diagram groups and paired/radial boundaries | `DiagramGroup`, `DiagramRegion` | [typed-flow](charts/typed-flow.rst), [typed-regions-paired](charts/typed-regions-paired.rst), [typed-regions-radial](charts/typed-regions-radial.rst) |
| Routed connections and cable/fuse treatments | `ConnectionStyle`, `ConnectionSkin`, `FuseConnectionSkin`, `QuarterInchCableSkin` | [line-electrical](charts/line-electrical.rst), [connection-arrows](charts/connection-arrows.rst), [connection-fuse](charts/connection-fuse.rst), [connection-cable](charts/connection-cable.rst) |
| Literal source, tokens, wrapping, emphasis and columns | `CodeFigure`, `TokenSpan`, `syntax_spans` | [code-literal](charts/code-literal.rst), [code-columns](charts/code-columns.rst), [code-markdown](charts/code-markdown.rst), [code-yaml](charts/code-yaml.rst), [code-benthic](charts/code-benthic.rst) |
| Digital clocks, signed decimals and units | `SevenSegmentDisplay` | [digital-display-neutral](charts/digital-display-neutral.rst), [digital-display-aqua](charts/digital-display-aqua.rst), [numeric-readouts](charts/numeric-readouts.rst) |
| Pointer and caret geometry | `ScreenPointer`, `ScreenCaret` | [screen-indicators-neutral](charts/screen-indicators-neutral.rst), [screen-indicators-aqua](charts/screen-indicators-aqua.rst), [resolved-mobile-snapshots](charts/resolved-mobile-snapshots.rst) |
| Positioned static desktops and window chrome | `Desktop`, `PlacedWindow`, `Window` | [desktop-neutral](charts/desktop-neutral.rst), [desktop-aqua](charts/desktop-aqua.rst), [window](charts/window.rst) |
| Scrolled monospaced terminal output | `TerminalView` | [terminal-scroll](charts/terminal-scroll.rst), [desktop-neutral](charts/desktop-neutral.rst) |
| Resolved screen snapshots | `ResolvedSceneService`, `RenderSession` | [resolved-mobile-snapshots](charts/resolved-mobile-snapshots.rst) |
| Weighted, measured and grid composition | `Figure`, `ChartView`, `Grid`, `Row`, `Column`, `MeasuredColumn`, `Sized` | [grid](charts/grid.rst), [widgets-rich-text](charts/widgets-rich-text.rst), [image-fit](charts/image-fit.rst) |
| Buttons, wrapped paragraphs and styled text spans | `Button`, `TextBlock`, `RichText`, `Span` | [widgets-rich-text](charts/widgets-rich-text.rst) |
| Embedded PNG fit policies | `ImageView`, `SceneImage` | [image-fit](charts/image-fit.rst) |
| Authored cubic/quadratic vector paths | `Path`, `PathView` | [vector-paths](charts/vector-paths.rst) |
| Scene primitives, typography, clipping and transparency | `Scene`, `Rectangle`, `Circle`, `Polyline`, `Group`, `Text`, `TextLayout`, `FontProvider` | [scene-typography](charts/scene-typography.rst), [vector-paths](charts/vector-paths.rst), [resolved-mobile-snapshots](charts/resolved-mobile-snapshots.rst) |
| Measured captions, keys and compact canvases | `AnnotatedFigure`, `FigureAnnotation`, `FigureComposer`, `CompositionOptions` | [annotated-figure](charts/annotated-figure.rst), [compact-composer](charts/compact-composer.rst), [scientific-explicit-panels](charts/scientific-explicit-panels.rst) |
| Coordinated skins and palettes | `WidgetSkin`, `AquaSkin`, `Skin`, `PaletteSkin` | [skin-neutral](charts/skin-neutral.rst), [skin-aqua](charts/skin-aqua.rst), [skin-benthic](charts/skin-benthic.rst), [skin-skittles](charts/skin-skittles.rst), [skin-watercolor](charts/skin-watercolor.rst), [skin-dusk](charts/skin-dusk.rst) |

## Scope

Screens are static rendered appearances. The desktop examples use neutral and Aqua window chrome. The mobile example is authored geometry, not a supplied iOS or Android skin. OS events, browser editing, animation timing, video encoding and application state transitions are outside this renderer. Snapshot state is supplied by callers.

Caching, raw RGBA export, resource limits and custom font configuration are service capabilities rather than additional picture types. Their API doctests and regression tests complement this visual inventory. `examples/rendering_inventory.py` is checked against gallery entries and public exports.
