# Directed audio graphs and schematic symbols

Unchartable now renders explicit directed graphs through the same SVG/Pillow
scene model as charts. Run `python examples/render_audio_graphs.py` for recording
and synthesis schematics plus a 53-symbol atlas in `build/audio-graphs/`.

```python
from pathlib import Path
from pyiv import get_injector
from unchartable import (
    DirectedGraph, GraphNode, GraphPort, GraphEdge,
    Figure, FigureService, ChartConfig,
)

graph = DirectedGraph(
    nodes=(
        GraphNode('osc', 'Oscillator',
                  (GraphPort('out', 'out', 'wave', kind='audio'),),
                  symbol='generator-sine'),
        GraphNode('speaker', 'Monitor',
                  (GraphPort('in', 'in', 'audio', kind='audio'),),
                  symbol='output-speaker'),
    ),
    edges=(GraphEdge('osc', 'out', 'speaker', 'in', label='mono'),),
    title='Signal flow',
)
service = get_injector(ChartConfig).inject(FigureService)
Path('signal-flow.svg').write_bytes(service.render(Figure(graph, 800, 500)).data)
```

Use `PillowChartConfig` to write PNG. Graphs are components and can sit beside
charts in a Grid or inside a Window. Graph rendering performs no synthesis,
analysis, capture, playback or video encoding.

## Nodes and connections

Each node has a stable ID, display label, explicit ports and an optional symbol.
`reference` can preserve a caller's semantic equipment path. A symbol does not
create ports or establish that a corresponding DSP implementation exists.
Unmapped nodes render as explicitly labelled blocks; unknown symbol IDs fail.

Edges identify source node/port and target node/port. Directions must be out→in.
If both ports declare `kind`, the kinds must match. A style is visual notation,
not a conversion between payload types. A converting device such as a microphone
has an acoustic input and an audio output, joined internally by its own semantics.
Multiple edges into one port require `allow_multiple=True`; that flag expresses
the caller's declared merge/summing policy and does not execute summation.

Six styles match the inspected Submediant vocabulary:

| ConnectionStyle | Appearance |
| --- | --- |
| ELECTRICAL | Thin solid arrow |
| BUS | Heavy solid arrow |
| ACOUSTIC | Dotted arrow |
| MUSIC | Long-dashed arrow |
| CONTROL | Dash-dot arrow |
| RECORDED | Paired rails and an arrow |

A legend shows the styles used in each graph. Set edge labels to identify channel
counts, payload schemas, distance or provenance. There is no inference of these
facts from the glyph or component name. Node port dots are actual declared ports;
line intersections never add semantic connections. Crossing edges use a background
gap rather than a junction dot. Explicit splitter/sum nodes communicate branching
or combination operators.

## Layout and limits

Automatic layout is deterministic and left-to-right for DAGs. It measures node,
port and title text, retains 64-pixel glyphs and routes orthogonal connections
around node rectangles. It fails if the figure is too small instead of shrinking
text or dropping nodes. Override `ChartConfig.get_graph_options()` to return
`GraphOptions(column_gap=..., row_gap=...)` for more space.

For feedback graphs, give every `GraphNode` a `position=(x,y)` in its local graph
viewport. All positions or none must be supplied. Cycles are permitted with
explicit positions, but their execution meaning remains the caller's concern.
The renderer still validates node clearance and connection routes.

`GraphLayout.plan(graph, width, height)` exposes measured boxes, exact port
anchors, and one route per input edge in input order for inspection/testing.
Override `get_graph_layout_class()` or `get_schematic_symbols_class()` through
pyiv Config hooks for alternative layouts or vocabularies.

This first implementation supports 40 nodes/100 edges per view. Ports are arranged
on the left/right sides of measured cards. Top/bottom ports, nested enclosures,
manual waypoints, optimal crossing minimisation, interactive selection and live
meter content are not implemented. The router avoids node obstacles and penalises
shared segments; dense graphs can still require a larger or separately authored
view. Edge labels need a sufficiently long free horizontal span. This is a
logical schematic, not a physical room plan or certified electrical drawing.

## Submediant adapter

`component_graph(component, symbols=..., connection_styles=...)` consumes the
structural interface of Submediant's `ComponentDefinition` without importing
Submediant. It retains immediate children, actual ports and actual connections.
Parent inputs/outputs become separate labelled boundary nodes; this avoids
inventing a cycle by combining both directions into one parent node.

```python
from unchartable import component_graph

graph = component_graph(
    component_definition,
    symbols={'osc': 'generator-sine', 'filter': 'internal-filter'},
    # Optional: one explicit ConnectionStyle per component.connections entry.
)
```

Without `connection_styles`, connections use plain electrical presentation.
Pass styles explicitly for acoustic, musical, control, bus or recorded references.
Child interiors are abstracted, not recursively expanded. Their semantic path is
retained in `GraphNode.reference`. This adapter does not replace Submediant's
coverage/provenance accounting, port-schema validation or observation system.

The adapter was checked against the actual local ComponentDefinition/Port/
InternalConnection models, loaded in isolation from Submediant's DSP-heavy
package initializer. The ordinary full application import was unavailable in
Unchartable's environment because NumPy is not installed. Integration into
Submediant's existing production renderer has not been performed.

Run `python examples/render_submediant_component.py` with a sibling Submediant
checkout to render a cello string voice using its real model classes. This
example reconstructs the topology from `BowedInstrumentDefinition` and does
not invoke Submediant DSP or alter its repository.

## Static audio displays

`LevelMeter(values, labels, peaks=...)` renders 1–32 channel magnitudes in dBFS.
Call `dbfs(linear_magnitude)` to convert a nonnegative linear magnitude; zero
maps to the configured floor. Values are observations supplied by the caller:
the meter does not capture audio or infer peaks. Both renderers consume the same
meter scene. Run `python examples/render_audio_display.py` for an SVG and PNG
desktop mockup with a chart and stereo meter.

## Symbol provenance and packaging

The 53 glyphs and aliases were normalized from the user's original
`rl337/submediant/src/submediant/data/schematic/{catalog.json,symbols.svg}`.
Instrument families include bowed/plucked strings, keyboards, drums, wind and
voice; the catalogue also covers generators, processors, microphones, outputs,
meters and control. Violin, viola and cello intentionally resolve to one bowed
string family glyph, distinguished by the instance label.

Geometry is stored as shared path/text records in packaged JSON, not as an
SVG-only drawing dependency. Original provenance and the source SVG SHA-256 are
preserved in that file. `scripts/import_submediant_symbols.py /path/to/submediant`
reproduces the conversion. The artwork is original functional vocabulary, not
copied manufacturer art or a claim of IEC/USITT certification. These microphone
pattern glyphs are symbolic, not calibrated polar-response plots.

## Skin-controlled symbol strokes

Override `WidgetSkin.schematic_style()` to return `SchematicStyle`. The default
inherits the widget skin's ink and its chart background/border colours. Original
SVG artwork is normalized into geometry plus fill/stroke intent: source black
paint is replaced by the skin foreground, and unfilled outlines remain unfilled.
The original source files themselves are not modified.

```python
from unchartable import WidgetSkin, SchematicStyle, ChartConfig

class DarkSchematic(WidgetSkin):
    def schematic_style(self):
        return SchematicStyle(
            foreground='#f5dc90', background='#141c30', border='#708090',
            stroke_width=3, border_width=2,
        )

class Config(ChartConfig):
    def get_widget_skin(self):
        return DarkSchematic()
```

The same tokens govern symbol outlines, filled marks, glyph text, wires, arrowheads,
port dots, node borders and legends. Bus and recorded-reference widths and dash
lengths scale proportionately, preserving distinguishable connection semantics.
Stroke widths are logical scene pixels and are applied before Pillow supersampling;
SVG and PNG retain the same intended weight. The current 64-pixel glyph layout
supports stroke widths from 0.5 to 3.5 and border widths from 0.5 to 4 pixels.
Antialiasing and renderer-specific stroke joins can still differ slightly.

For direct catalogue use, pass `symbols.geometry(id, style=skin.schematic_style())`.
The legacy `geometry(id, color)` form overrides colour with the default line weight;
it does not resolve a skin. Run `python examples/render_symbol_skins.py` for the
light/thin and dark/heavy comparison in SVG and PNG.
