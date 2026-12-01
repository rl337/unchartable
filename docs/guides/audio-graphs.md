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

`studio_graph(studio)` takes a validated Submediant `EquipmentStudioDefinition`
or `RecordingStudioDefinition`. It projects actual device component ports,
`studio.routing` (including derived microphone arrivals), and master L/R
endpoints into a directed schematic. Known device kinds use the original
instrument/microphone/mixer/room symbols; unknown kinds stay labelled blocks.
Acoustic arrivals are dotted, cables are solid, and master outputs use bus
lines. Override glyphs by device ID with `symbols={'mic': 'pattern-cardioid'}`
and individual route styles with `connection_styles={(source_id, source_port,
target_id, target_port): ConnectionStyle.BUS}`. Set `acoustic_labels=True` to
show authored distances when there is room for edge labels.

With both projects installed in one Python environment, render a studio file:

```sh
python examples/render_submediant_studio.py ../submediant/studios/session-ensemble.equipment.json
```

The example writes SVG and Pillow PNG under `build/audio-graphs/`. The adapter
does not infer room membership from a diagram: Submediant owns the validated
studio, microphone arrivals, polar responses, and audio processing. The current
graph represents signal paths; spatial room plans and nested component detail
are separate views to add later.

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

Graph connections default to a 3-pixel stroke. Their width is independent of
symbol strokes. In `schematic_style()`, use `SchematicStyle(edge_width=3,
edge_outline='#142b50', edge_outline_width=1)` for a one-pixel outline on each
side of the line and arrowhead. `edge_outline=None` disables it. Dashed styles,
paired recorded-value rails, and legend samples keep the same treatment in SVG
and Pillow. Routing clearance accounts for the outline width.
Run `python examples/render_arrow_styles.py` for a visual comparison.
Connection skins round routed corners with quadratic Bézier curves, limited
to 18 pixels and half the adjacent segment lengths. Solid strokes and fuse
cords use actual vector curves; dashed patterns and fuse decoration positions
use shared curve sampling. The burn boundary splits the curve, so the flame
and charred section follow the rounded route in both renderers.

## Playful connection skins

Fuse and cable colours inherit from `WidgetSkin.schematic_style()` by default.
Its accent, foreground, and background derive a `ConnectionPalette` for the
cord, char, flame, core, cable, outline, metal, highlight, and direction marker.
Override `SchematicStyle.connection_colors` with a complete palette to art-direct
a theme. Individual `FuseConnectionSkin` or `QuarterInchCableSkin` colour
arguments override that palette; `None` means inherit. This includes small
details such as socket metal and highlights. Run
`python examples/render_connection_palettes.py` for light, dark, and green examples.

Connection appearance can also replace the cord and endpoint geometry entirely.
Override the pyiv Config hook with a `ConnectionSkin` instance:

```python
from unchartable import ChartConfig, FuseConnectionSkin

class FuseConfig(ChartConfig):
    def get_connection_skin(self):
        return FuseConnectionSkin(progress=0.6)
```

The fuse has charred cord behind a flame, twisted fresh cord ahead, and a metal
socket at the destination. `progress` ranges from 0 to 1 along route length,
including bends; at 1 the flame is extinguished. The setting applies to all
connections in that render. Callers can render successive progress values for
animation. Timing, playback and video encoding remain caller responsibilities.
SVG and Pillow consume the same shapes. Run
`python examples/render_fuse_connections.py` for the preview and graph example.

Custom skins subclass `ConnectionSkin` and implement `geometry(points, style,
paint, terminal=True)` plus `clearance(paint)` for routing space. Legend samples
use `terminal=False`. The fuse retains the dashed/paired style vocabulary, but
replaces arrowheads with sockets, so use the standard skin when arrow direction
or UML endpoint notation is essential. Flame decorations can require larger
gaps in dense diagrams; the layout does not optimize decorative overlap between
separate edges.

Fuse sockets work with ordinary nodes. For a labelled bomb body, set
`GraphNode(..., shape=BombNodeShape())` for a circle, or
`shape=BombNodeShape(rounded_rectangle=True)` for a rounded rectangle. Node
shape and connection skin are independent. Bomb colours are configurable with
`fill`, `highlight`, and `text`; labels and ports remain part of the graph.
Custom `NodeShape` subclasses supply measured dimensions, boundary anchors,
body geometry, port colour, and symbol placement. Circular bomb ports lie on
the circumference, while the router clears the entire bounding box.
Run `python examples/render_bomb_nodes.py` to compare the three destinations.

For audio patch cables, return `QuarterInchCableSkin()` from
`get_connection_skin()`. It draws a rubber cable along the Bézier route with
metal quarter-inch-style plugs and strain relief at both ends. A small square
marks the source; a triangle points toward the target. These symbols express
the directed graph relationship, not an electrical property of a physical cable.
The configurable colours are `cable`, `outline`, `highlight`, `metal`, and
`marker`. Run `python examples/render_audio_cables.py` for SVG and PNG examples.
Plugged-in ends hide the metal tip and show only the handle and strain relief
outside the node. Set `source_plugged=False` or `target_plugged=False` on
`QuarterInchCableSkin` to reveal the corresponding metal tip. These are visual
states; they do not remove edges from the graph or alter audio execution.
Routing reserves a longer straight section for the plug before the first bend.
Custom connection skins can provide `node_overlay(points, style, paint)`,
`terminal_lead()`, and `port_inset()` for similar fittings.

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
