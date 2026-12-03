# Rendering additions after 0.2.0

These additions are implemented in the working tree for the planned 0.3.0 release;
0.2.0 installations do not contain them. Existing adapters remain supported.
Check the installed version before removing a downstream workaround.

| Need | Native API | Executable example |
|---|---|---|
| Transparent inactive digits and RGBA ink | `SevenSegmentDisplay(hide_inactive=True, lit='#00aa8880')`; `Figure(background=...)` accepts RGBA | [Readout](../reference/charts/translucent-readout-neutral.rst) |
| Horizontal fitting without shrinking height | `Text(max_width=...)`; resolved text and snapshot overrides accept `max_width` | [Fitted text](../reference/charts/fitted-text.rst) |
| Supplied min/max bins, spectra and mono/stereo levels | `CompactWaveform`, `CompactSpectrum`, `CompactMeter` | [Waveform](../reference/charts/compact-waveform-neutral.rst), [spectrum](../reference/charts/compact-spectrum-neutral.rst), [meter](../reference/charts/compact-meter-neutral.rst) |
| Signed scientific comparisons | `ColorScale(midpoint=0, transform='symlog', linear_threshold=1)`; matching `PanelScale` settings | [Signed map](../reference/charts/signed-scale-neutral.rst) |
| Dense category labels and deliberate highlights | `Axis(label_wrap=75, label_angle=60, label_overflow='error')`; `Series(colors=..., color_labels=...)` | [Dense labels](../reference/charts/dense-labels-neutral.rst) |
| Measured schematic output | `create_figure_service().graphs.plan(...)`, `GraphPlan`, `GraphPort(anchor=..., normal=...)` | [Stereo recording](../reference/charts/studio-routing.rst) |
| Symbol identity and reusable drawings | `SchematicSymbols.metadata(name)`, `.content_identity`, `.geometry(name)` | [Symbol sheet](../reference/charts/symbols.rst) |
| Feedback, grouping and regional containment | `TypedDiagram(groups=..., regions=..., region_orientation='vertical')` | [Feedback](../reference/charts/graph-feedback.rst), [regions](../reference/charts/grouped-regions.rst) |
| Orientation and network placement | `GraphOptions(direction='TB', algorithm='network', seed=0, iterations=80)` via Config; per-model `direction`/`layout` overrides | [Network](../reference/charts/graph-network.rst) |

Text fitting uses `min(1, max_width / natural_advance)`. It neither expands short
text nor changes glyph height. Empty text is unchanged; whitespace uses its
natural advance. Resolved explicit newlines fit independently. Combining
`wrap_width` and `max_width` is rejected; viewport clipping remains separate.

The colour transform is linear inside ±threshold: `v / threshold`. Outside it is
`sign(v) * (1 + log10(abs(v) / threshold))`. An explicit midpoint maps to the
neutral colour and the centre of the key, with each transformed half-domain
mapped separately. Missing cells retain the missing colour; observations outside
fixed bounds clamp visually. Values themselves are never changed.

Compact components consume observations directly: no FFT, binning, inferred
normalization or signal processing. Missing waveform bins need two `None`
extrema. Missing spectral samples break lines. Missing meter channels remain
unlit; peaks are supplied separately. Disable axes for the 48×80 stereo face.

Grouped bars may omit `None` observations; stacked/share data still require
complete rows so their totals remain defined. Explicit colours override the skin
only for those observations, with corresponding legend entries. Wrapped labels
reject words wider than their wrap width. The default overflow policy rejects
collisions; `clip` explicitly clips each category slot.

Graph plans expose immutable tuples of measured boxes, port anchors, routes,
edge endpoint IDs and caption bounds. Normalized explicit anchors lie on a body
boundary, with cardinal outward routing normals. Custom bodies still implement
`NodeShape`; this does not infer physical terminals from decorative symbols.
Symbol metadata anchors are normalized viewport references: left `(0, .5)`,
right `(1, .5)`, top `(.5, 0)` and bottom `(.5, 1)`, in that order. Multiply
coordinates by 64 to use the bundled glyph viewport. They are not equipment pins.
The content identity includes these anchors so metadata caches invalidate when
the attachment contract changes.
Parents may identify abstract families with no drawable glyph; application-only
classifications belong in a custom catalogue provider. Unknown IDs raise
`ValueError`. Catalogue content identity includes aliases and geometry.

Hierarchy placement condenses strongly connected components for ranking without
changing semantic edges. Inheritance cycles remain invalid. Flat groups cannot
cross regions or overlap membership. Region orientation controls the region
cells independently of edge direction; member placement uses available space.
Radial regions preserve declared order and may require a larger canvas.

`TypedDiagram(boundary_style='paired-dotted')` draws two dotted strokes per
region divider, each in its owning region's skin colour, and dotted group
outlines. Headings sit on their own side of the divider and normally align with
it; a nonzero `DiagramRegion.label_angle` overrides that alignment. Dots are
shared scene geometry, so SVG and Pillow use the same spacing and widths. The
native default `outline` retains closed solid boundaries.

The compatibility adapter translates divider orientation explicitly:

| Adapter `regionLayout.orientation` | Native `region_orientation` | Regions |
|---|---|---|
| `vertical` | `horizontal` | Left / right |
| `horizontal` | `vertical` | Above / below |

With more than two regions the adapter defaults to radial partitions; explicit
`regionLayout='paired'` selects paired cells. Adapter `boundaryStyle` defaults
to `paired-dotted`, with `outline` available explicitly. Native orientation
continues to describe arrangement rather than divider direction.

Routing checks outward terminal leads as well as the connecting path. It tries
a bounded set of terminal-side pairs and reserves each measured edge caption
before routing later edges. The full nine-node deployment fixture retains all
seven semantic edges and labels at 2400×1800 through 4000×4000. Smaller canvases
may correctly report insufficient region space.

Network placement uses a seeded, bounded force calculation followed by measured
grid packing to prevent overlaps. It is not an unconstrained force simulation.
`GraphOptions` admits at most 60 nodes/120 edges, allows lower configured limits,
and accepts 1–200 iterations. `graphs.capabilities()` reports these settings.
Admission does not guarantee that every topology fits every canvas. Measured
size/clearance errors require a larger canvas, larger gaps or explicit positions.

Keep compatibility shims while consumers migrate and qualify their own renders.
No adapter deprecation or removal is part of this additive change.
