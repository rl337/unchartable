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
| Skins | Custom immutable palette; Socials named skins not yet ported |
| Numeric X | Explicit coordinates; dates not yet parsed |
| Stacked/share area, log/reversed axes, bubble sizes, density | Deferred |
| Pie, doughnut, category/dataset rings | Deferred |
| Side annotations, measured wrapping, compact height | Deferred |
| Scientific panels and heatmaps | Deferred |
| Whiteboard, class model, DI and signal-flow diagrams | Deferred |
| CSV import, browser editor and drafts | Remain in Socials |

This first library increment establishes the renderer boundary and tested core
charts, not complete Socials parity. Subsequent migrations should preserve source
validation semantics and gain public API fixtures before being marked complete.
The original root-level SVG prototype is preserved but excluded from packaging.
