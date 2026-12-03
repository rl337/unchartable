# Shared rendering implementation progress

One release remains the target. This file records completed increments without
claiming that the release has shipped. All eight implementation chunks are now
complete in the checkout; publication and downstream verification remain.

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

## First four feature chunks

Chunks 1–4 are implemented in the current checkout, covering seven feature
stories. Typography exposes ink bounds, advance and baseline metrics, real
weight/style selection and explicit errors for unavailable styles. Text
compression is intentionally unsupported and rejected by the scene adapter.

The public scene service validates geometry, properties and resource budgets
before encoding, supports deterministic snapshots and returns caller-owned RGBA
frames with the Pillow configuration. Embedded PNG validation is bounded;
interlaced PNGs are explicitly unsupported.

Numeric/date charts now preserve repeated X observations and accept up to 5,000
rows. Category-share rings use a common denominator and enforce visible ring
thickness after gaps. Structured annotations measure explanatory text and keys.
Gaussian scatter supports density, circles and both, with displayed-axis
bandwidth, peak-relative density, stable bubble areas and independent highlights.

Regression fixtures cover the review findings: viewport scrollbar opacity,
supplied-font weight limits, visible ring thickness, invariant highlighted
bubble geometry, matching bubble keys and matching density scale endpoints.
Public API/adapter documentation and thirteen gallery examples accompany these
features.

Chunks 5–8 are completed in the following increment. No package was published
and downstream adoption has not been revalidated against these source changes.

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

Final verification: ./run_checks.sh passed all 248 tests, built 54 rendered
examples across six families and verified ten skill discovery copies. Density,
category rings and typography previews were visually inspected. The earlier
regression increment passed 205 tests and 41 gallery examples.

Benchmark evidence: `scripts/benchmark_observations.py` measured 1,001 and 5,000
observations under allocation tracing. The 5,000-row line SVG took 0.249 seconds
after font warmup; its traced peak was 4.64 MB. The 5,000-point density grid took
53.53 seconds with tracing and peaked at 1.85 MB. These are single-run diagnostic
measurements, not comparable cold/warm trials or a speedup claim. Full performance
qualification belongs to chunk 8.

## Final four feature chunks

All twelve feature stories are implemented in the current checkout, alongside
R1/R3 regressions. The release version remains undecided and nothing was published.

| Chunk | Implementation evidence |
|---|---|
| 5. Displays and indicators | Content-measured SevenSegmentDisplay; signs, decimals, suffixes and configurable geometry/colours; anchored/scaled ScreenPointer and ScreenCaret; resolved snapshot integration; two-skin transparent examples. |
| 6. Typed diagrams | Class/interface/provider cards, fields/methods/abstract/scope/qualifier; validated relationship and signal/observation roles; source diamonds/target triangles; flow shapes, flat groups and 2–6 paired/radial regions; rotated boundary labels, obstacle-aware smooth routing and caption clearance; strict document adapter. |
| 7. Source figures | Literal cell grid with tabs/blank lines; numbering, wrapping and continuation gutters; consecutive columns; supplied token spans and optional whole-document Pygments grammar; independent emphasis and contrast-adjusted syntax colours; compact default height. |
| 8. Reuse and qualification | Injected RenderSession; bounded layout/shaping/face/digest caches; immutable input keys and mutable-input bypass; explicit invalidation; stable backend/configuration/font identities; raw frame ownership; cold/warm benchmark for fixed/changing/snapshot cases. |

Focused tests cover semantic input contracts, measured geometry, rendering in both
backends, grammar state, palette contrast, snapshot seeking, font-file changes,
custom provider identity and cache bounds. Two independent reviews produced six
findings, all resolved with regression coverage; details are in the review log.
The 12,070-character source fixture verifies convenience/session compatibility.

Final verification: `./run_checks.sh` passes **306 tests**, builds **76 gallery
examples** across six families and verifies ten matching skill copies. Display,
indicator, provider diagram, radial boundary and code previews were inspected.
Generated previews and benchmark JSON remain under `build/`.

### Remaining release gates

- Select a version and commit/publish the authorised release separately.
- Consumers exercise that exact package before removing workarounds or fallbacks.
- Browser pixel parity, event simulation, audio/video work and application state
  remain downstream; none is claimed by the portable fixtures.
- Text compression and interlaced embedded PNG remain explicitly unsupported.
- Typed document translation rejects browser-only placement objects; its bounds
  are 40 nodes/100 edges. Code cells currently support printable ASCII/Latin-1,
  not wide or combining source glyphs. These limits are documented and tested.

### Repeat-render benchmark results

Five samples per case and phase, with allocation tracing enabled. Cold includes
service construction and cleared typography caches; warm reuses one session.
These measurements are diagnostic and are not browser/video throughput promises.

Environment: Python 3.15.2; macOS-27.2.1-arm64-arm-64bit-Mach-O.

| Case | Cold median (s) | Warm median (s) | Cold peak traced MB | Warm peak traced MB |
|---|---:|---:|---:|---:|
| fixed_scene | 6.6851 | 0.0107 | 86.60 | 1.47 |
| changing_text | 6.7687 | 0.0148 | 77.38 | 1.47 |
| changing_series | 6.9228 | 0.0297 | 77.38 | 1.54 |
| snapshot_seek | 6.9438 | 0.0153 | 77.37 | 1.54 |

Snapshot runs assert pixel-identical base frames after both changed states.
The JSON records all samples, cache counters and backend/font metadata.
No optimisation speedup target was assumed. Cache/identity correctness is
covered separately by tests, including caller mutation and custom fonts.
