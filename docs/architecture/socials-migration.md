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
| Numeric X | Explicit coordinates and date/datetime X values |
| Stacked/share area, log/reversed axes, bubble sizes, density | Implemented; density is a 2D count histogram |
| Pie, doughnut, category/dataset rings | Implemented as composable components |
| Side annotations, measured wrapping, compact height | Data-space wrapped annotations and measured text implemented; side-note layout and compact chart sizing deferred |
| Scientific panels and heatmaps | Aligned vertical panels with shared axes; matrix heatmaps |
| Whiteboard, class model, DI and signal-flow diagrams | Directed signal-flow graphs implemented; whiteboard/class/DI-specific notation deferred |
| CSV import, browser editor and drafts | Remain in Socials |

This first library increment establishes the renderer boundary and tested core
charts, not complete Socials parity. Subsequent migrations should preserve source
validation semantics and gain public API fixtures before being marked complete.
The original root-level SVG prototype is preserved but excluded from packaging.
