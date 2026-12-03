# Socials migration history

This document records the original adapter implementation. Those adapters are
removed from current source for planned 0.4.0 after the maintainer confirmed
native migration. See [current migration status](../guides/native-api-migration.md).
Published 0.3.0 remains unchanged.

Source inspected: local `~/dev/socials/tools/studio`, including uncommitted work.
Its current implementation is browser JavaScript/SVG, with Canvas PNG export;
Python serves assets. No existing Pillow renderer was found. The Pillow backend
in Unchartable is new. The consumer subsequently reported adoption of published 0.1.0 in issue #2.
The additions below are implemented in this checkout; downstream adoption of
the next release is not yet verified.

| Capability | Status in Unchartable |
| --- | --- |
| Bar, line, area, scatter | Implemented as Python inputs and shared layout |
| Grouped, signed stacked, percentage bars | Implemented |
| Missing line samples | Paths break at None |
| SVG and PNG exports | Native SVG and optional Pillow |
| Renderer/service DI | pyiv Config hooks and constructor injection |
| Skins | Four Socials named palettes and resolved color tokens via `socials_skin`; CSS fonts are replaced by the injected font provider |
| Numeric X | Explicit coordinates and date/datetime X values |
| Stacked/share area, log/reversed axes, bubble sizes, density | Implemented; density is a 2D count histogram |
| Pie, doughnut, category/dataset rings | Implemented as composable components |
| Side annotations, measured wrapping, compact height | `SocialsChartService` accepts existing rows/settings and preserves measured title, subtitle and source; side/top captions and compact sizing implemented with Unchartable geometry |
| Scientific panels and heatmaps | `SocialsPanelService` accepts studio.panels v1 with explicit bins/samples, masks, shares, markers and named scales |
| Whiteboard, class model, DI and signal-flow diagrams | Native TypedDiagram now supports flow, class, injection and signal kinds; browser editing remains external |
| CSV import, browser editor and drafts | Remain in Socials |

This first library increment establishes the renderer boundary and tested core
charts, not complete Socials parity. Subsequent migrations should preserve source
validation semantics and gain public API fixtures before being marked complete.
The original root-level SVG prototype is preserved but excluded from packaging.

See [consumer adapters](../guides/consumer-adapters.md) for supported settings,
bounded differences and validation. The Python APIs do not replace JavaScript
imports in a browser; connecting the host remains a separate consumer change.
Gaussian density, highlighted scatter groups and category-share rings are now
accepted by the adapter in this checkout. The general `density` helper remains
a histogram and is not a Gaussian-density compatibility implementation.

## Remaining release chunks implemented in the checkout

The typed diagram implementation was compared with `whiteboard.mjs` endpoint
rules, `diagrams.mjs` card/group/region validation and `text.mjs` literal-cell,
contrast and column semantics. These informed the Python models; browser editing,
layout options and worker orchestration were not copied. Typed document aliases
are accepted by `socials_diagram`; unsupported options fail explicitly. Shared
40-node/100-edge bounds and paired/radial region options are documented differences.

`CodeFigure` now owns literal monospace cells, token spans, contrast correction,
wrapping, emphasis and consecutive columns. Optional Pygments grammars replace
the browser worker's tokenization mechanism. Synthetic fixtures verify multiline
state and source fidelity; no sibling checkout is required by automated tests.
New display/indicator components and reusable sessions share existing services.
These source changes are not evidence of downstream adoption or
verification against a published package. Consumers must test the eventual exact
release before removing fallbacks.
