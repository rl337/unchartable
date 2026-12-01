# Socials migration status

Source inspected: local `~/dev/socials/tools/studio`, including uncommitted work.
Its current implementation is browser JavaScript/SVG, with Canvas PNG export;
Python serves assets. No existing Pillow renderer was found. The Pillow backend
in Unchartable is new. Socials remains unchanged.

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
| Whiteboard, class model, DI and signal-flow diagrams | Directed signal-flow graphs implemented; whiteboard/class/DI-specific notation deferred |
| CSV import, browser editor and drafts | Remain in Socials |

This first library increment establishes the renderer boundary and tested core
charts, not complete Socials parity. Subsequent migrations should preserve source
validation semantics and gain public API fixtures before being marked complete.
The original root-level SVG prototype is preserved but excluded from packaging.

See [consumer adapters](../guides/consumer-adapters.md) for supported settings,
bounded differences and validation. The Python APIs do not replace JavaScript
imports in a browser; connecting the host remains a separate consumer change.
Gaussian density, highlighted scatter groups and category-share rings are not
accepted by the current Socials adapter. The general `density` helper remains
a histogram and is not a Gaussian-density compatibility implementation.
