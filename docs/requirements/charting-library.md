# General charting library

## Requirements

- **CHART-01:** Unchartable MUST expose charting through a reusable Python library.
- **CHART-02:** Chart data, validation, and layout MUST be independent of any one
  output renderer. SVG MUST be treated as a renderer rather than the chart model.
- **CHART-03:** Migration work MUST inspect the visualization implementation in
  `socials` and explicitly record which capabilities are ported, deferred, or changed.
  A complete port MUST NOT be claimed without corresponding validation.

- **CHART-04:** Renderer and service wiring MUST use pyiv Config hooks and
  constructor injection. Domain data SHOULD remain injector-agnostic. Global
  injectors, service locators, and string factory registries MUST NOT replace
  typed bindings. Renderer options belong to the owning renderer.
- **CHART-05:** Invalid or nonfinite observations MUST fail explicitly. Missing
  line observations MUST break paths. Bars MUST support zero and negative values.
- **CHART-06:** Both backends MUST consume shared scene primitives. Renderers
  MUST NOT recompute chart scales, stacking, or normalization.

DI procedure: [configuration ownership](../../.cursor/skills/di-config-ownership/SKILL.md).
Validation procedure: [data-driven tests](../../.cursor/skills/data-driven-tests/SKILL.md).

## Acceptance anchors

A consumer can construct a chart without renderer-specific SVG elements.
Renderer implementations consume shared layout results rather than independently
recomputing scales or chart semantics. Ported capabilities have public-API tests.
These contracts are covered by `tests/test_chart_rendering.py` for the new package.
The root-level legacy prototype is retained for reference and excluded from packaging.

## Source clarification

Native consumer regressions are exercised by `tests/test_consumer_adapters.py`:
scientific-panel geometry, retained studio graphs and resolved scene nodes.
Original application input documents remain as historical fixtures. Supported
scope and explicit differences
are documented in [consumer adapters](../guides/consumer-adapters.md). These tests
do not establish that the downstream applications have switched renderers.

The inspected local `socials/tools/studio` currently generates SVG in JavaScript
and exports PNG through browser Canvas. Its Python code serves assets. The
Pillow implementation mentioned in discussion has not been located; Pillow is a
candidate backend, not an existing implementation to claim as imported.

Procedure: [project-docs](../../.cursor/skills/project-docs/SKILL.md), with the
Unchartable migration checklist. Detailed feature parity and packaging decisions
remain to be specified during migration.
