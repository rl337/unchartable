# Shared rendering release stories

Status: all eight implementation chunks complete in the local checkout; see
[verified increments and remaining release gates](shared-rendering-progress.md).
The stories below remain acceptance targets, not claims of shipped capabilities. All features from
issues [#2][i2] and [#4][i4], plus regression fixes [#1][i1] and [#3][i3], target
one release. The version number is not yet selected. Implementation can use
small changes; the release gate covers the whole scope.

Personas are defined in [the project persona catalogue](personas.md). Existing
[charting requirements](../requirements/charting-library.md),
[public API requirements](../requirements/public-api.md) and
[gallery requirements](../requirements/example-gallery.md) continue to apply.
Implementation entries below name existing foundations, not promised new API
names. Validation entries describe work to add, not evidence of passing tests.

## observe_repeated_coordinates

**Persona:** `taloneth`. **Title:** Preserve every supplied observation.

**Narrative:** Taloneth wants to chart observations that share a time or numeric coordinate
without losing samples or inventing different labels, including larger datasets.

**Acceptance:** Support 1,001 and 5,000 observations where appropriate; keep the
Socials 60-category bar limit separate. Separate observation identity from
labels. Preserve equal-X stable order, values and missing-line breaks; define
duplicate categorical-label policy explicitly. No silent aggregation or
implicit downsampling. Document resource/performance bounds.

**Implementation:** `chart_model.py`, `chart_axes.py`, `socials_adapter.py`.
**Validation:** Extend `tests/test_chart_axes.py`, `test_chart_rendering.py` and
`test_consumer_adapters.py` with numeric/date duplicates, missing samples and
boundary-size fixtures; measure time/memory for the larger cases.
**Source:** [#2, P1][i2].

## compare_category_shares

**Persona:** `wayne_chung`. **Title:** Compare shares against one common total.

**Narrative:** Wayne wants to show each category's contribution as its own ring, while
making the remainder and common denominator clear to a reader.

**Acceptance:** A=2, B=3, C=5 yields separate 20/30/50 percent rings against 10.
Keep this mode distinct from segmented dataset rings normalised independently.
Use skin-coordinated muted remainders. Preserve colours, ordering, denominator
and outer-to-inner order. Support zero
centre cutout for multiple datasets where geometry permits. Reject negative or
zero-total inputs and unreadably thin rings with actionable limits. Expose the
mode through the consumer adapter.

**Implementation:** `radial_charts.py`, `socials_adapter.py`.
**Validation:** Extend `tests/test_figure_components.py` and
`test_consumer_adapters.py`; exact fractions, muted remainder styling, cutout/thickness boundaries and
skin-coordinated SVG/PNG fixtures.
**Source:** [#2, P1][i2].

## explain_figure_encodings

**Persona:** `jill`; secondary: `alice`, `alien`.
**Title:** Export figures that explain their own marks.

**Narrative:** Jill wants to place legends, scales, notes and sources beside a chart so a
reader understands the figure without referring back to the authoring tool.

**Acceptance:** Structured legends, quantitative colour scales, bubble-size
keys, explanatory notes, sources and relationship notation accompany title and
subtitle. Measure them with the configured fonts. Keep axis labels with plots;
allow figure keys left/right. Compact height fits annotations and plot minima.
Overflow fails explicitly, without clipping, discarding notes or shrinking text.
Preserve custom skins and font choices; extend the existing composer.

**Implementation:** `socials_adapter.py`, `composition_layout.py`,
`text_layout.py`, `font_provider.py`.
**Validation:** Extend `tests/test_composition_layout.py` and
`test_consumer_adapters.py`; four palettes, left/right/fixed/compact layout,
long captions, multiple keys, bounds and inspection at intended embedded width.
**Source:** [#2, P2][i2].

## show_relative_density

**Persona:** `taloneth`. **Title:** Explain density without hiding selected observations.

**Narrative:** Taloneth wants to show a smoothed distribution, individual observations or both,
and emphasise groups without changing the distribution being described.

**Acceptance:** Gaussian smoothing occurs after numeric/log/reversed coordinate
transforms, in displayed-axis space. Bandwidth is an axis fraction; the adapter
preserves the 160×120 cell-centre grid, approximately three-bandwidth bounded
neighbourhood, peak normalisation to one and 0.02–0.18 bandwidth settings.
Keep the histogram helper semantically distinct. Highlighted groups have
skin-selected colours and a legend, drawn above other points even with a
density-only background. Selection never changes density inputs, normalisation
or bubble-area meaning. Export definition, bandwidth, normalisation and size key.

**Implementation:** `scientific_charts.py`, `chart_layout.py`,
`socials_adapter.py`; depends on `explain_figure_encodings` for complete output.
**Validation:** Extend `tests/test_scientific_charts.py` and
`test_consumer_adapters.py`; deterministic grids with declared numerical
tolerance, linear/log/reversed axes, unchanged density under selection and
matching SVG/PNG overlay order and legends.
**Source:** [#2, P1][i2].

## explain_typed_relationships

**Persona:** `wayne_chung`; co-author: `wiggle_mouse`; readers: `bob`, `alien`.
**Title:** Draw systems with unambiguous relationships.

**Narrative:** Wayne wants to explain software types and services; Wiggle Mouse
wants to explain equipment and signal stages. Both need readable cards and
connections that preserve relationship meaning and direction. Bob can trace
the supplied signal path without mistaking an observation for an audio route.

**Acceptance:** Measured class/interface/provider cards include fields/methods,
abstract classes and optional provider scope/qualifier. Distinguish inheritance,
implementation, dependency, binding, provision, association and composition.
Inheritance triangles touch base/interfaces; composition diamonds touch source
owners; DI bindings express configuration, not ownership. Typed document and
endpoint-role validation distinguish signal flow from observation; in the
Socials contract a terminal display observes exactly one sound stage and has no
outgoing edges. Preserve arrow direction independently of hierarchy order.

Classical flowchart shapes, flat containment groups and 2–6 regions support
paired/radial boundaries and readable boundary labels. Shared obstacle-aware
smooth connectors have tangent-continuous joins and hollow heads without opaque
patches. Fit node/edge/group/rotated-region labels and enforce clearance.

**Implementation:** `directed_graph.py`, `graph_layout.py`, `graph_routing.py`,
`node_shapes.py`, `connection_curves.py`, `text_layout.py`.
**Validation:** Extend `tests/test_directed_graph.py`, `test_node_shapes.py` and
`test_connection_curves.py`; hierarchy, DI, audio/observation, grouped flowchart
and multi-region examples; invalid kinds/roles, marker orientation, label
clearance and SVG/PNG inspection. Implement as several reviewable increments.
**Source:** [#2, P3][i2].

## publish_faithful_code_figures

**Persona:** `wayne_chung`. **Title:** Present source code without changing it.

**Narrative:** Wayne wants to turn source text into a readable figure that preserves its
characters and ordering while adding optional explanatory emphasis.

**Acceptance:** Preserve literal characters, indentation, blank lines, Markdown
markers and tab stops on a measured monospace grid. Optional line numbers,
explicit wrapping, continuation markers and consecutive columns read down then
across. Accept supplied token spans separately from rendering and offer an
optional maintained grammar integration. Multiline state survives column breaks.
Skin-based syntax colours and independent line/range emphasis maintain at least
4.5:1 text contrast. Default to full-width body, optional small heading and
compact height. Unsupported glyphs and overflow fail explicitly.

**Implementation:** `text_layout.py`, `font_provider.py`, `components.py`,
`composition_layout.py`; new code-figure component name remains to be designed.
**Validation:** Extend `tests/test_text_layout.py` and add a focused code-figure
test module; Python multiline strings, Markdown fences/checklists, YAML and
unwrapped ASCII alignment, exact character/order/advance checks, numbering,
continuations and standalone SVG/PNG examples.
**Source:** [#2, P4][i2].

## render_validated_scene_snapshots

**Persona:** `fangore`. **Title:** Validate and render resolved scenes through a public API.

**Narrative:** Fangore wants to submit resolved geometry and scene states, learn about invalid
inputs before expensive rendering, and seek between states deterministically.

**Acceptance:** Document a backend-neutral public scene service/factory over
existing geometry, separating validation/layout from encoding with pyiv hooks.
Expose resolved-node capabilities and actionable node-ID/property diagnostics.
Reject duplicate IDs, unknown snapshot targets, invalid geometry, unsupported
fonts/text features, malformed embedded images and resource-limit violations.
Unsupported properties never silently disappear. Each snapshot overrides base;
omitted properties revert to base, not previous snapshots. Preserve explicit
font/skin injection and document scene compatibility/versioning.

**Implementation:** `scene.py`, `neostudio_adapter.py`, `render_api.py`,
`chart_config.py`, `renderers/base.py`.
**Validation:** Extend `tests/test_consumer_adapters.py` and `test_render_api.py`;
layout-only validation, base→changed→base seeking, invalid-input fixtures,
resource boundaries and standalone SVG/PNG examples. No event interpretation.
**Source:** [#4, P1 scene API][i4].

## measure_portable_typography

**Persona:** `fangore`; secondary: `jill`.
**Title:** Measure exactly the text that will be drawn.

**Narrative:** Fangore wants to align text by its visible shape or advance width and select
portable font styles without machine-dependent substitutions.

**Acceptance:** Expose full ink bounds, advance width and documented baseline/
line metrics from the drawing shaper. Define empty text, spaces, descenders,
combining marks and multiline behaviour; distinguish ink from advance bounds.
Select family/role and real weight/style consistently in measurement/drawing.
Permit explicitly supplied IBM Plex and packaged defaults, without host-font
assumptions or silent substitutions. Define horizontal compression separately
from wrapping/clipping: support it consistently or publish an explicit unsupported
capability/error policy for this release (the source request allows either).

**Implementation:** `text_layout.py`, `font_provider.py`, `scene.py`,
`neostudio_adapter.py`, both renderers.
**Validation:** Extend `tests/test_text_layout.py`, `test_font_provider.py` and
`test_consumer_adapters.py`; Hello/gyp centering, whitespace, combining marks,
normal/bold/italic/mono, metric assertions and declared raster tolerances.
Use packaged or redistributable test fonts; supplied-font browser comparisons
are separate from portable automated tests and do not require pixel identity.
**Source:** [#4, P1 typography][i4].

## draw_reusable_digital_displays

**Persona:** `jill`. **Title:** Fit digital readouts to their content.

**Narrative:** Jill wants to draw clocks and numeric displays at different sizes with
consistent styling and no hand-positioned digit geometry.

**Acceptance:** Seven-segment digits, colon, decimal point, optional sign and
suffix such as AM/PM; configurable thickness, spacing and lit/unlit colours.
Define unsupported-character behaviour. Layout follows text and geometry,
not fixed panel dimensions or offsets. Use existing components and skins.

**Implementation:** `audio_displays.py`, `components.py`, `widget_skin.py`,
`text_layout.py`.
**Validation:** Extend `tests/test_audio_displays.py`; 5:59 AM→6:00 AM,
negative readout, decimal, suffix sizing, unsupported characters, transparent
backgrounds, two skins, non-default sizes and SVG/PNG examples.
**Source:** [#4, P2 displays][i4].

## anchor_screen_indicators

**Persona:** `fangore`. **Title:** Place pointers and carets precisely.

**Narrative:** Fangore wants to draw a pointer or caret at an application-supplied position
without its apparent target moving as the scene is transformed.

**Acceptance:** Reusable skin-coordinated primitives expose explicit hotspot/
anchor and bounds, stable under scene translation/scaling. No movement, focus
or blinking logic belongs in the primitives.

**Implementation:** `scene.py`, `components.py`, `widget_skin.py`,
`neostudio_adapter.py`.
**Validation:** Extend `tests/test_composition_widgets.py` and
`test_consumer_adapters.py`; transformed anchor/bounds assertions and two-skin
SVG/PNG examples.
**Source:** [#4, P2 screen primitives][i4].

## consume_owned_raster_frames

**Persona:** `pete`; secondary: `fangore`, `jill`.
**Title:** Composite rendered pixels without encoding them first.

**Narrative:** Pete needs production graphics ready for composition without an unnecessary
PNG round trip. His production tooling can obtain pixels directly while keeping
the existing file-oriented rendering options.

**Acceptance:** Supported Pillow image or specified RGBA buffer documents size,
stride/channel order, alpha convention, ownership and mutability. Encoded APIs
remain available and share drawing code. Caller mutation cannot corrupt later
frames. Alpha correctness from regression R3 below gates acceptance.

**Implementation:** `renderers/pillow_renderer.py`, `renderers/base.py`,
`render_api.py`, `chart_config.py`.
**Validation:** Extend `tests/test_render_api.py`; decoded PNG/raw agreement
with declared tolerance, dimensions/stride/alpha checks and mutation isolation.
**Source:** [#4, P2 in-memory output][i4].

## reuse_reproducible_rendering_services

**Persona:** `pete`. **Title:** Reuse services with predictable costs and invalidation.

**Narrative:** Pete wants to render successive frames with reusable services and know
when changed rendering inputs invalidate previously cached output.

**Acceptance:** Reuse renderer/font/shaping/layout services. Bound caches and
make invalidation explicit; relevant font identities, styles, content, dimensions
and options participate in keys. Expose backend/font reproducibility identities
or document how to obtain them. Benchmark fixed scenes, changing text and
changing series and repeated resolved snapshots (including base→changed→base)
separately, cold/warm time and memory with environment details.
Do not assume a speedup target before measuring. Reuse existing fixed axis
domains for animation; do not introduce a separate animated chart model.

**Implementation:** `text_layout.py`, `font_provider.py`, `chart_config.py`,
`renderers/pillow_renderer.py`, `chart_axes.py`.
**Validation:** Extend `tests/test_font_provider.py`, `test_render_api.py` and
`test_chart_axes.py` for invalidation/fixed-domain behaviour; add a reproducible
benchmark under `scripts/`, emitting results under `build/`. Existing caches
are foundations, not proof of complete acceptance.
**Source:** [#4, P2 efficiency][i4].

## Required bug regressions — not user stories

These are release blockers. Add tests demonstrating the reported failure on the
unfixed implementation, then pass the same tests with the fix. Record that
before/after evidence; a passing test that never exercised the defect is not
sufficient. Implementation evidence is recorded in the progress document.

### R1 — Compact single line panel ([#1][i1])

Use the issue's exact one-series fixture: xEdges=[0,1,2,3], x=[0.2,1.3,2.7],
values=[2,None,8], domain=[0,10], benthic skin and declared labels. Cover empty/
short captions, default/explicit compact settings, SVG and Pillow. Assert valid
plot dimensions, actual sample coordinates, null gap, domain and labels. Retain
fixed-canvas and multi-panel cases. Extend `tests/test_consumer_adapters.py`.

The defect is a 425-unit compact minimum leaving 305 units after margins while
the composer requires 320. Exercise the constraint boundary, not just a large
canvas that masks the inconsistency.

### R3 — Transparent coloured edges ([#3][i3])

Use the reported transparent 300×100 scene with opaque red Hello gyp at (20,20),
size 40, packaged fonts. Assert nonempty partially covered edge pixels; opaque
red ink retains red near 255 with coverage in alpha (zero-alpha RGB unspecified).
Add other colours and composite over black, white and saturated backgrounds.
Exercise all supported supersampling scales with justified tolerances.

Audit paths/strokes, overlapping colours, clipping, nested groups, group opacity
and embedded RGBA images. Preserve opaque output and intentionally translucent
colours. Include analytic compositing checks so a final blanket unpremultiply
cannot pass while breaking overlaps. Add `tests/test_raster_alpha.py` (planned),
document the straight/premultiplied contract and reuse it for raw raster output.
The reported symptom is evidence; its root cause still needs investigation.

## One-release completion gate

- Every story has passing semantic/geometry fixtures and applicable SVG/PNG
  coverage; numerical assertions are distinct from raster tolerances.
- New public APIs have docstrings and runnable examples; new components/modes
  and skins have gallery coverage. Public examples use general rendering terms.
- Synthetic fixtures are self-contained; sibling checkouts, production media
  and machine-specific fonts are not test dependencies.
- R1 and R3 have demonstrated failing-before/passing-after regressions.
- `./run_checks.sh` passes in the activated virtual environment; inspect generated
  outputs at their intended sizes. Generated artifacts remain under `build/`.
- Update migration documentation and publish one version with migration notes;
  downstream projects verify that exact released package before dropping
  workarounds/fallbacks. This plan does not itself authorise publishing.
- Track compression's explicit capability decision; do not silently omit it.
- Consumer event simulation, DSP, browser editing, hosting, timeline evaluation,
  placement/tracking/occlusion and audio/video encoding remain downstream.

Suggested implementation dependency order: R1/R3; shared metrics and scene
contracts; observation/ring work; annotations then density; displays/pointers
and raw output; typed diagrams/code figures; benchmark-driven optimisation.
This orders changes within one release, not separate release promises.

[i1]: https://github.com/rl337/unchartable/issues/1
[i2]: https://github.com/rl337/unchartable/issues/2
[i3]: https://github.com/rl337/unchartable/issues/3
[i4]: https://github.com/rl337/unchartable/issues/4
