# Shared rendering implementation progress

One release remains the target. This file records completed increments without
marking the entire release or its feature stories complete.

## First increment: regressions and raster foundation

- R1 / issue #1: compact height now accounts for the composer's 320-unit plot
  minimum plus 120 units of margins. The exact one-panel reproducer failed in
  six default/explicit compact cases before the fix. Regression coverage now
  checks both backends, empty/short captions, fixed sizing, non-midpoint samples,
  explicit Y domain and the missing-line break. Existing multi-panel tests remain.
- R3 / issue #3: rasterise vector/text coverage into a mask, then composite the
  requested colour using source-over. This avoids aggdraw blending colour against
  transparent black. Each translucent primitive is composited separately; no
  final blanket unpremultiply is applied. Opaque flat primitives can draw directly.
  The initial regression matrix failed 37 subcases before the fix. It now covers
  RGB ink, text, filled/stroked paths, all four supersampling scales, backgrounds,
  overlaps, nested opacity, clipping, embedded RGBA and intentional translucency.
- `PillowRenderer.render_rgba(scene)` returns a caller-owned Pillow image. PNG
  encoding delegates to that same path. Pixel equality and mutation isolation are
  tested. The public scene facade and complete in-memory story rollout are still
  pending; no performance improvement is claimed.

Baseline: 200 tests passed before new regressions. The first full post-change
suite passed with 205 tests. Additional strengthened coordinate checks and the
opaque-flat fast path are included in the final verification run.

## Remaining scope

All twelve feature stories remain pending full acceptance. The raster foundation
partially implements `consume_owned_raster_frames`. Next work is public scene
validation and typography, followed by the chart/diagram/display stories and
measured efficiency work in the release plan. No package was published and no
consumer workaround has been removed by this increment.

## Ordered implementation chunks

These are reviewable implementation chunks within one release, not separate
release commitments. Each chunk updates its stories' evidence, public docs,
examples and applicable SVG/Pillow checks before the next dependent chunk.

| Chunk | Story IDs | Completion boundary |
|---|---|---|
| 1. Typography | `measure_portable_typography` | Full ink/advance/baseline metrics; consistent real font styles; explicit compression capability decision. |
| 2. Public scenes and raster access | `render_validated_scene_snapshots`, `consume_owned_raster_frames` | Public DI-backed validation/layout/render service, actionable node/property errors, resource limits, deterministic snapshots and documented raw RGBA ownership. Builds on the completed raster foundation. |
| 3. Data compatibility | `observe_repeated_coordinates`, `compare_category_shares` | 5,000 observations, stable repeated coordinates, missing-data preservation and common-denominator rings exposed through adapters. Independent of scene work. |
| 4. Figure explanations and density | `explain_figure_encodings`, `show_relative_density` | Measured structured annotations first; Gaussian density and invariant highlighting consume those keys and legends. Depends on typography. |
| 5. Display components | `draw_reusable_digital_displays`, `anchor_screen_indicators` | Content-sized seven-segment readouts and stable pointer/caret anchors across skins and backends. Uses shared typography and scene contracts. |
| 6. Typed diagrams | `explain_typed_relationships` | First typed cards/edge roles, then groups/regions, then routing/clearance qualification. Keep these as separate implementation steps under the same story. |
| 7. Source figures | `publish_faithful_code_figures` | First literal text/grid fidelity, then wrapping/numbering/columns, then token spans and optional grammar integration. Uses shared typography/composition. |
| 8. Reuse and qualification | `reuse_reproducible_rendering_services` | Bounded caches and invalidation, backend/font identities, cold/warm time and memory measurements for fixed/changing/repeated snapshots; final release-wide acceptance. |

Current verification: final `./run_checks.sh` passed all 205 tests, built 41
examples across six families and verified ten canonical/discovery skill pairs.
The transparent overlapping-text example was inspected over black, white and
green backgrounds. Feature chunks above remain pending.
