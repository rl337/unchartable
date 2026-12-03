# Post-0.2.0 adoption: triage and implementation plan

Status: all eight chunks implemented locally; release publication remains pending. All requests in issues [#5][i5], [#6][i6]
and [#7][i7] are accepted into this release scope. Classification distinguishes
validation needs; it is not an exclusion or deferral mechanism. Target: one
additive 0.3.0 release, delivered in eight reviewable implementation chunks.
A version is a planning target until publication, not an availability claim.

Use the existing [named personas](personas.md). Bugs get regression records;
new outcomes get stories. Preserve 0.2.0 native APIs, compatibility imports,
Config overrides, source data and existing regression tests. Build features in
native models/services and keep consumer adapters as translations.

## Evidence and scope inventory

Reviewed issue bodies and comments on 2026-12-02 (Pacific), against tagged
`v0.2.0`, commit `1730eab7ad83c0ff7a8860a2b7e9bda38f3e2c28`.
Issues #5–#7 have no comments at this inspection. Consumer test results below
are reported by their issue authors, not independent downstream reruns here.
Local probes used the matching source checkout; its editable-install metadata
still reported 0.1.0, so these are not claimed as fresh installed-wheel probes.

| Request | Current evidence / classification | Chunk |
|---|---|---|
| #7.3 alpha overshoot | Reproduced: one alpha-128 rectangle yields maximum alpha 149. Correctness bug; reconstruction ringing is a hypothesis to verify. | 1 |
| #7.2 RGBA display/background paint; hide inactive segments | Both RGBA constructors reject the supplied colours. API extension/consistency gap; preserve current `unlit=None` semantics. | 1 |
| #7.1 horizontal max-width fitting | Reproduced: resolved text rejects `max_width`. Previously explicit unsupported capability; accepted feature. | 2 |
| #5.1 compact waveform/spectrum/meters | Reproduced 48×80 Figure rejection. Full-chart layout is also unsuitable; accepted compact components. | 3 |
| #5.2 diverging and symmetric-log scales | ColorScale is two-stop linear. Scientific PanelScale already has symmetric diverging stops; extend/reuse rather than duplicate. | 4 |
| #5.5 dense category labels and per-observation bar colours | Axis/Series lack the requested policies; accepted features. | 5 |
| #5.3 graph bodies, anchors, edge-label measurement and geometry output | NodeShape and GraphLayout.plan already exist; strengthen their contract and shared measurement. Two-microphone production failure was on 0.1.0, not yet requalified. Entire request remains accepted. | 6 |
| #5.4 symbol metadata and catalogue identity | resolve/geometry exist; immutable semantic metadata/content identity are missing. Accepted extension. | 6 |
| #6.1 cyclic automatic flow | Exact three-node cycle rejects at both reported canvas sizes. Accepted auto-layout capability, preserving semantic restrictions. | 7 |
| #6.2 group-aware placement | Exact architecture fixture rejects because the computed boundary contains unrelated nodes. Automatic-placement correctness/usability gap. | 7 |
| #6.3 groups within regions and orientation translation | Both combinations reject at both sizes. Existing documented restrictions; accepted native/adapter extensions. | 7 |
| #6.4 directions, force/network layout, limits and discoverability | Existing typed bounds are 40/100; documented missing policies. All requested policies and bounded 60/120 qualification are in scope. | 8 |

The exact four diagram documents are retained in
`tests/fixtures/consumers/adoption-0.2.0-diagrams.json`. On the baseline,
`cycle`, `architecture`, `regions` and `combined` respectively reject with
cyclic hierarchy, unrelated group members, invalid region layout, and disallowed
groups/regions at both 1600×1000 and 2400×1800. These are initial failing cases,
not passing acceptance tests. Do not turn known failures into permanent expected
failures or tests asserting the rejection as the desired new behaviour.

## Delivery order

| Chunk | Work | Dependencies | Visible example to add |
|---|---|---|---|
| 1 | Alpha reconstruction, RGBA display/background paints, hidden segments | None | Translucent clocks on contrasting backgrounds |
| 2 | Shared horizontal text fitting and snapshot support | None; use chunk 1 alpha regressions | Fitted text with three anchors and mixed font styles |
| 3 | Compact measured waveform, spectrum and segmented meters | Chunk 1 for transparent paint qualification | 48×80 stereo face; 140-high signal/spectrum panels |
| 4 | Shared diverging and symmetric-log scientific scales | None | Signed shared-scale heatmaps with missing cells and colour bars |
| 5 | Wrapped/rotated category labels and per-bar colours | Reuse chunk 2 measured text geometry where appropriate | Eleven-band comparison with deliberate highlights |
| 6 | Graph measurement, anchors, route/label bounds, symbol metadata | None; shares typography measurement | Two-microphone rig and symbol metadata/anchor sheet |
| 7 | Cycle-tolerant flow, group-aware placement, groups inside oriented regions | Chunk 6 | Feedback loop; architecture groups; grouped regional deployment |
| 8 | LR/TB/BT/RL, deterministic force/network policy, bounded limits | Chunks 6–7 | Same relationships under each policy; qualified 60/120 graph |

Sequence is a dependency plan, not a promise that every chunk has equal size.
Keep commits small inside each chunk. A passing partial increment does not close
an umbrella issue before its other requests are implemented and released.

## Regression records

### alpha_reconstruction_bounds — #7.3, chunk 1

Reproducer: render `Scene(64,64,(Rectangle(10,10,30,30,'#00ff0080'),))`
with `create_scene_service(PillowChartConfig).render_rgba(...)`; inspect the alpha
extrema. Baseline observed `(0,149)`; a lone uniformly alpha-128 primitive must
not gain opacity. Inspect Pillow coverage/compositing and final resampling before
choosing a policy. Do not clamp a whole scene to one primitive's alpha.

Acceptance: text/path/rectangle alpha 64/128/192 at all supported supersampling
settings; separate colour fidelity from opacity bounds; legitimate overlap may
increase opacity. Include nested opacity, clipping, nontransparent backgrounds,
raw/decoded-PNG equality and existing opaque-red edge coverage. Document the
chosen reconstruction policy and its antialiasing tradeoffs. Keep geometry/data
assertions separate from declared raster tolerances.

Touchpoints: `renderers/pillow_renderer.py`, `scene_service.py`,
`tests/test_raster_alpha.py`, `tests/test_scene_service.py`.

### automatic_group_containment — #6.2, chunk 7

Use the retained architecture document at both canvas sizes. A planner that
accepts automatic group layout needs to place group members together, reserve
title space, and exclude unrelated nodes. Test membership and boundary geometry
independently of rendered pixels. Failed layouts need actionable extent/clearance
information; enlarging a canvas is not the proposed fix for bad grouping.

### studio_route_qualification — #5.3, chunk 6

Build a self-contained source → two microphones → stereo console → master
fixture, with acoustic distance labels and electrical L/R routes, at 1900×1450.
Compare labelled/unlabelled plans and qualify the current result before changing
routing. The earlier production report is not sufficient to assert a new bug.
Regardless of that outcome, implement the requested supported geometry and label
measurement APIs. If failure is reproduced, retain failing-before/passing-after
evidence. Consumer provenance, recursive expansion and signal selection stay local.

## Feature stories and acceptance

All story IDs below are stable within this plan. Names/roles come from the
existing project catalogue. API details here are proposed design constraints;
new exported names will be selected during implementation and documented then.

### translucent_readouts

**Persona:** `jill` — Jill McCormick; `fangore` supports integration.
**Narrative:** Jill wants readable translucent readouts that blend into a scene
without an unwanted grid of inactive segments or a separately drawn background.
**Source/chunk:** #7.2 / 1.
**Acceptance:** Explicit RGBA lit/unlit colours and Figure background; an explicit
hide-inactive option, preserving `None` as skin default. Suffix paint/opacity
matches its readout. Test transparent and half-opacity paints, AM/PM, named skin
defaults, two contrasting backgrounds, and numerical source-over composition.
**Implementation:** `digital_display.py`, `components.py`, shared paint validation,
SVG/Pillow renderers. Keep existing RGB palette contracts compatible.
**Validation:** Extend display/scene/alpha tests; standalone recipe and gallery.

### fit_single_line_text

**Persona:** `fangore` — Fangore; Jill reviews the result.
**Narrative:** Fangore wants a supplied line to fit a narrow screen label while
retaining its vertical size, shaping and alignment.
**Source/chunk:** #7.1 / 2.
**Acceptance:** Positive finite max width; horizontal factor
`min(1,max_width/natural_advance)`; no upscaling. Preserve baseline/vertical ink,
weight/style and shaped glyphs. Use fitted advance for all anchors. Define empty
and whitespace-only behaviour without division by zero. Explicit newlines split first, then each line fits independently. Empty
lines keep their vertical spacing and use factor 1; whitespace uses its shaped
advance. Reject simultaneous max-width fitting and automatic wrapping rather
than silently choosing one. Clipping remains an independent viewport operation;
this story does not introduce ellipsis. Advertise capabilities and validate state overrides.
**Implementation:** `text_layout.py`, `scene.py`, both renderers,
`resolved_scene.py`; reusable native geometry rather than an adapter-only feature.
**Validation:** Short/long text, three anchors, descenders, combining marks,
bold/italic, invalid widths, snapshot base→changed→base and SVG/Pillow geometry.

### compact_observation_faces

**Persona:** `wiggle_mouse` — Wiggle Mouse; Bob reads the result.
**Narrative:** Wiggle Mouse wants small equipment faces to show supplied signal
observations without losing peaks, gaps or timing to full-report decorations.
**Source/chunk:** #5.1 / 3.
**Acceptance:** Axis-optional min/max waveform, spectrum and segmented mono/stereo
meters; qualify a 48×80 stereo viewport and 140-high waveform/spectrum. Explicit
positions, bounds, units, extrema and missing observations survive. No FFT,
normalization or fabricated samples. A small component within a larger Scene is
acceptable; lowering Figure's minimum alone does not satisfy the story.
**Implementation:** `audio_displays.py`, `scientific_charts.py`, `components.py`,
shared scene composition.
**Validation:** Independent extrema/gap/position assertions, viewport containment,
invalid bounds and SVG/Pillow exports; compact recipes with meaningful units.

### compare_signed_scientific_maps

**Persona:** `taloneth` — Taloneth.
**Narrative:** Taloneth wants signed comparisons whose neutral point, small
changes and large changes remain interpretable across several related maps.
**Source/chunk:** #5.2 / 4.
**Acceptance:** Explicit neutral midpoint/diverging stops and symmetric-log linear
threshold; fixed shared bounds, missing cells and labelled colour bars. Define
transform, midpoint, clamping and validation precisely. Preserve linear defaults.
Test equal positive/negative magnitudes, zero, both threshold boundaries,
out-of-range and missing values; scale keys use the same transform as cells.
**Implementation:** `scientific_charts.py` ColorScale, `scientific_panels.py`
PanelScale and colour bars, `chart_axes.py` only where shared semantics warrant it.
**Validation:** Numerical mapping tests and SVG/PNG fixtures; signed-map recipe.

### readable_dense_categories

**Persona:** `taloneth` — Taloneth; Wayne Chung authors explanatory reports too.
**Narrative:** Taloneth wants long category names and deliberate highlights to
remain readable without stretching a report far beyond its intended panel.
**Source/chunk:** #5.5 / 5.
**Acceptance:** Measured wrapping/rotation, explicit fit/overflow policy, eleven
frequency-band labels and custom fonts. Per-observation bar colours preserve
values/order/missing observations and grouped/stacked/share semantics. Coordinate
palette fallback and legends so deliberate highlights remain explained.
**Implementation:** `chart_axes.py`, `chart_model.py`, `chart_layout.py`, shared
text geometry. Do not mistake horizontal compression for wrapped labels.
**Validation:** Bounds/ink/label-placement tests plus data invariance, invalid
colour-length cases, missing bars and both output backends; dense report recipe.

### inspect_measured_graph_geometry

**Persona:** `fangore` — Fangore; Wiggle Mouse supplies rigs.
**Narrative:** Fangore wants measured bodies, ports, labels and routes to be
available for reliable diagrams and application-owned manifests.
**Source/chunk:** #5.3 and #6 shared foundations / 6.
**Acceptance:** Preserve/extend existing NodeShape and GraphLayout.plan. Return
stable node/port/route identifiers and measured label bounds, with explicit port
anchors and routing lead directions. Label dimensions participate before final
routing/extent decisions. Report required extent or actionable sizing diagnostics.
Keep label/node/other-label clearance; qualify the two-microphone fixture.
**Implementation:** `node_shapes.py`, `directed_graph.py`, `graph_layout.py`,
`graph_routing.py`, `typed_diagram_layout.py`; share measurements without erasing
notation-specific semantics.
**Validation:** Public plan/anchor contracts, non-default body/port arrangements,
clearance assertions, actionable small-canvas failures and SVG/Pillow examples.

### inspect_symbol_catalogue

**Persona:** `fangore` — Fangore.
**Narrative:** Fangore wants stable symbol identities and attachment information
so integrations can reuse shared drawings without maintaining duplicate catalogues.
**Source/chunk:** #5.4 / 6.
**Acceptance:** Immutable canonical identity, aliases, family/parent relationships
and normalized anchors where meaningful; stable content identity for caches.
Document reusable scene geometry (already available) or SVG-definition access.
Preserve resolve/geometry. Do not invent generic ancestry for application-only
classifications; document extension ownership and unknown/absent metadata.
**Implementation:** `schematic_symbols.py`, bundled symbol JSON, graph anchors.
**Validation:** Independent catalogue/alias fixtures for all current symbols,
immutable outputs, deterministic identity and identity changes on content changes.

### arrange_feedback_and_containment

**Persona:** `wayne_chung` — Wayne Chung; Preek and Bob read the relationships.
**Narrative:** Wayne wants feedback loops and grouped systems to arrange themselves
without changing what the arrows mean or placing an unrelated component inside
the wrong boundary.
**Source/chunk:** #6.1–3 / 7, including automatic_group_containment regression.
**Acceptance:** Three-node cycle and retry loop with distinct nodes; cycle handling
for placement never rewrites semantic edges or permits invalid inheritance cycles.
Flat groups arrange together, with title and edge-label clearance. Permit groups
alongside a complete region partition: a node can belong to one of each; a group
must remain within one region. Reject nested groups and cross-region groups.
Specify paired orientation independently of edge direction and translate
`regionLayout: {orientation: vertical|horizontal}` explicitly. Preserve declared
region order, 2–6 regions, radial subdivisions, boundary strokes and rotated labels.
Qualify two oriented regions and three regions containing groups/cross-region arrows.
**Implementation:** `typed_diagram.py`, `typed_diagram_layout.py`, shared routing,
`socials_adapter.py` translation. No DSP scheduling or application events.
**Validation:** Retained issue documents, geometry containment/exclusion and
semantic invariance; cycles, architecture and grouped-region gallery recipes.

### select_bounded_layout_policy

**Persona:** `wayne_chung` — Wayne Chung; Pete qualifies production cost.
**Narrative:** Wayne wants to choose a readable orientation or network view while
preserving the direction and meaning of every relationship.
**Source/chunk:** #6.4 / 8.
**Acceptance:** LR/TB/BT/RL independent of semantic direction. A deterministic,
bounded force/network path with explicit seed/iteration policy for general
relationships. Retain notation/port/observation restrictions. Qualify 60 nodes and
120 edges; if defaults remain 40/100, provide documented configurable limits
that can admit 60/120 with bounded resources. Measure time/memory; no unsupported
performance guarantees. Discoverable policies and actionable extent errors.
**Implementation:** graph/typed layout services, Config-owned layout/limit options,
public capability reporting and adapter translation. Domain models remain
injector-independent; no unbounded layout retries.
**Validation:** Direction permutations, deterministic repeatability, limit edges
and invalid settings, larger synthetic fixtures, cost measurements and gallery.

## Release and adoption gates

- Retain all current 337 checks and earlier bug regressions; establish failing
  evidence for new bugs before fixing them. Add semantic and numerical assertions
  alongside bounded raster comparisons, not only snapshots.
- Self-contained synthetic fixtures and packaged fonts; no sibling checkout,
  private recordings or browser required to run upstream tests.
- Every new public API has reference docs/doctests, every distinct rendering mode
  has a standalone recipe/gallery entry, and the capability inventory stays current.
- Maintain an explicit new-component × supported-skin matrix. Each supported
  combination has a runnable gallery example, using identical data across skins,
  plus SVG/Pillow qualification. Include neutral/Aqua and each named palette
  wherever that component supports them; do not substitute a default-skin example
  for the matrix. Record any genuinely unsupported combination explicitly rather
  than silently omitting it. Transparent readouts also cover two contrasting
  compositing backgrounds.
- Native Config/service hooks first; translation-only consumer adapters.
- Full checks, cross-platform CI, wheel/sdist/clean-install verification, then
  TestPyPI and identical-artifact PyPI promotion when release work is authorized.
- Publish migration mappings and the exact containing version. Consumers validate
  their installed pin before removing remaining workarounds.
- Do not deprecate existing shims during this additive release merely because
  their replacements are implemented. Follow the existing native migration guide.

## Existing issue bookkeeping

All seven issues are currently open. #6 reports removal of #1's workaround;
#7 confirms #3's original red-edge reproducer passes. Those provide closure
candidates for #1/#3 after recording 0.2.0 release/adoption evidence. Keep their
regressions. #2/#4 should record shipped scope and link remaining scope to #6/#7;
do not reopen already-shipped density, code figures, raw RGBA or session work.
This triage does not itself close or post comments on remote issues.

[i5]: https://github.com/rl337/unchartable/issues/5
[i6]: https://github.com/rl337/unchartable/issues/6
[i7]: https://github.com/rl337/unchartable/issues/7


## Independent plan review

Input package: baseline `1730eab7ad83c0ff7a8860a2b7e9bda38f3e2c28`, this plan,
project personas, the four retained diagram fixtures, cited implementation modules,
applicable repository rules and issue bodies #5/#6/#7. The reviewer had no author
conversation history and made no file changes.

One medium acceptance-completeness finding was accepted: the earlier release gate
covered distinct modes but did not explicitly preserve #5's new-component × skin
coverage requirement. The gate now requires the matrix, runnable gallery coverage
and both backends for each supported combination. The reviewer otherwise found
all numbered requests covered and the package ready for implementation without
author-chat context. Scale/layout policy details remain assigned implementation
work rather than claims of shipped behaviour.


## Implementation evidence

All eight chunks are implemented together. The public mapping and policy details
are in [Rendering additions after 0.2.0](../guides/adoption-followup.md).

| Chunk | Implementation and qualification |
|---|---|
| 1 | Nonnegative area reconstruction; RGBA display/background paints and hidden inactive segments. Alpha bounds at four supersampling levels, legitimate overlaps, nested opacity/clipping and raw/PNG parity on transparent/light/dark/partial backgrounds. |
| 2 | Shared horizontal glyph transform in SVG/Pillow, anchored fitting, explicit multiline resolved text and snapshot overrides. Empty/whitespace, combined marks, weights/styles and invalid widths covered. |
| 3 | Native compact min/max waveform, supplied spectrum and mono/stereo segmented meter. Missing bins/observations, explicit extrema/positions, 48×80 stereo face, measured axis bounds and 140-high reports covered. |
| 4 | Shared linear/diverging/symmetric-log mapping for Heatmap and ScientificPanels, neutral keys and adapter preservation. Thresholds, symmetry, inverse mapping, missing/clamped values and native/adapter equality covered. |
| 5 | Wrapped/rotated labels with explicit error/clip policy, per-observation bar colours and legend entries. Eleven categories, custom font ink, missing grouped bars and stacked/share values covered. |
| 6 | Public GraphPlan labels/extent/endpoint identity, explicit normalized anchors/outward normals, custom bodies, metadata/aliases/content identity. Retained 53-symbol catalogue fixture and 1900×1450 two-microphone acoustic/electrical plan covered. |
| 7 | SCC cycle placement, measured group titles, group-aware paired/radial regions and explicit adapter orientation. Four exact issue documents render at 1600×1000 and 2400×1800; cross-region membership rejected. |
| 8 | Four directions applied to outer groups and members, deterministic seeded bounded network placement, discoverable limits. 60-node/120-edge synthetic network passes; invalid settings/limits and inheritance cycles rejected. |

The gallery has 136 executable examples across seven families, including all six
skins for new compact components, translucent readouts, signed scales and dense
labels. SVG and Pillow qualification covers every new component/skin pair.
Representative PNGs were visually checked for labels, routes and containment.

A fresh isolated process rendered the 60-node/120-edge network SVG at 4000×4000
in 1.56 seconds, producing 448,280 bytes with 158,842,880 bytes peak process RSS
on the development host. Reproduce with
`python scripts/qualify_graph_layout.py`; the JSON report is written under
`build/adoption-review/`. This includes Python/font initialization and is one
qualification sample, not a throughput or memory guarantee. Network iterations
are capped at 200; model admission is capped at 60 nodes and 120 edges. Canvas,
caption and routing checks still apply.

### Independent implementation review resolution

Two independent read-only review passes used the baseline SHA, this plan, working
implementation/tests, retained fixtures and gallery package without author chat.
All reported findings were accepted:

- Compact upper tick clipping: measured left margin and reserved top ink; added
  viewport-bound assertions including long numeric tick labels.
- Radial group ordering and long titles: group-aware radial packing and measured
  title reservation; added both reproductions.
- Studio standalone recipe continuation: repaired executable source/recipe;
  verified doctest and site generation.
- Grouped direction: applied policy inside groups and added four permutations.
- Custom-font glyph overhangs: measured transformed ink rather than advances
  or fixed line rectangles, including ink-aware line spacing; added portable
  overhang and stacked-accent fixtures with four-unit inter-line clearance.
- Qualification gaps: added nested clipping/background matrix, contrasting
  readout gallery backgrounds and the isolated cost measurement above.

No issue was closed remotely, no compatibility shim was deprecated, and no
release artifact was published by this implementation task. Consumers should
retain installed-version checks until 0.3.0 is actually published.

Final independent recheck confirmed every reported finding resolved, including
the exact six-combining-mark fixture at 0°, 90° and −90°. No concrete review
blockers remain. Full validation: `./run_checks.sh` — 408 tests, 136 generated
gallery examples, metadata checks and whitespace checks pass.

### Consumer review: symbol anchor completion

[Submediant's source-commit review](https://github.com/rl337/unchartable/issues/5#issuecomment-7366831990)
qualified commit `8e45a63e9e9d27320fd3859ce5292b2377c37cdc`: nine downstream
chart/artwork checks, the actual five-node/six-edge recording fixture in both
formats, compact/scientific renders and all 53 symbol metadata records passed.
This is source qualification; the consumer's production pin remains 0.2.0.

The remaining four-slot metadata gap is corrected locally: anchors now preserve
left/right and append top/bottom. Coordinates are explicitly normalized 0–1;
multiply by 64 for bundled glyph coordinates. Content identity includes anchors
to invalidate stale metadata caches. The exact four-anchor regression failed
before the correction and covers every canonical symbol and alias afterwards.
Other consumer reviews are still pending; no new release is authorized yet.

### Consumer review: regional deployment and boundary notation

Socials' source review found three remaining gaps in the first candidate: its
full nine-node deployment still failed routing, adapter divider orientation was
reversed, and solid closed outlines lost the paired dotted notation. The review
also specified radial default partitioning for more than two regions. The exact
input is retained in `tests/fixtures/consumers/socials-deployment.json`, including
three regions, two Helm groups and all seven labelled edges.

- Routing now checks terminal exits and tries at most sixteen side pairs. Each
  edge caption is measured and reserved before later connectors are routed.
  Actual curved paths are checked against nodes, boundary headings and captions.
  The full deployment passes at 2400×1800 and 4000×4000 in SVG and Pillow, in both
  explicit paired and radial modes, without deleting edges or captions.
- Adapter vertical/horizontal describe divider direction and map to native
  horizontal/vertical region arrangement. Coordinate assertions cover both.
  More than two adapter regions default to radial; explicit mode strings remain
  available. Native arrangement semantics are unchanged.
- The explicit native `boundary_style='paired-dotted'` policy draws two coloured
  dot rows per divider, headings on their owning side, and dotted group outlines.
  The adapter selects this policy by default. Native `outline` remains available.
  Shared Circle/path geometry keeps dots and rotated headings consistent across
  SVG and Pillow. Eight runnable gallery recipes cover both paired orientations
  and the full radial deployment across all six skins.

Independent review reproduced one regression in slanted input-node anchors:
rectangular clearance bounds initially rejected a valid terminal leaving its
own silhouette. Accepted and fixed by exempting only that terminal's own
bounding enclosure; other nodes and all captions remain obstacles. The existing
parallelogram regression and all eleven focused typed/consumer-region checks pass.
The independent recheck reports no remaining concrete routing/geometry/policy
findings. Downstream approval and release publication are still pending.
