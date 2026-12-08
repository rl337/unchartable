# Static figures and OS-style widgets

Implemented first increment: `Figure`, `Window`, `Column`, `ChartView` and
`TerminalView`, with `WidgetSkin` and a Tiger-era-inspired `AquaSkin`. These are
static components for documents, blogs and host applications. No NeoStudio dependency.
They are not exact OS replicas. Complete desktop shells and interactive behaviour
are not implemented.

A Component implements `arrange(context, width, height)` and returns local scene
primitives. Column gives children explicit weighted heights and clips each viewport.
Window reserves measured chrome and padding. ChartView re-lays out its Chart at
its assigned size rather than scaling a pre-rendered bitmap. Existing chart inputs,
stacking and rendering APIs remain available.

FigureService is constructor-injected through ChartConfig/PillowChartConfig.
Override `get_widget_skin()` for chart/token colours; its `chart_skin()` supplies
the embedded chart palette. Override `get_skin_pack()` (or rely on the default
Aqua→`aqua` / else→`neutral` mapping) for Window/Button chrome from an SVG Skin
Pack. Packaged skins also ship `flowchart-basic` and the complete `bubble-trouble` pack.
BiscuitBox artwork is excluded from this release. Existing `get_skin()`
overrides still take precedence for bare charts.
`WidgetSkin.window_chrome` / `button` are removed — do not restore them.
Domain components never retrieve an injector.

```python
from pyiv import get_injector
from unchartable import (
    Chart, Series, ChartView, Window, Figure, FigureService,
    PillowChartConfig, AquaSkin,
)

class Config(PillowChartConfig):
    def get_widget_skin(self):
        return AquaSkin()

chart = Chart(('A', 'B'), (Series('Measured', (2, 5)),))
figure = Figure(Window('Analysis', ChartView(chart)), width=960, height=640)
result = get_injector(Config).inject(FigureService).render(figure)
# result.data contains transparent RGBA PNG bytes; the caller chooses where to save.
```

PNG now supports transparent backgrounds. Existing charts retain their opaque
skin backgrounds. Scene Group supports local translation and rectangular clipping
in both renderers; nested clips intersect. TerminalView has explicit line scrolling
and clips long rows without wrapping. It is plain monospace text, not an ANSI
terminal emulator. Pillow uses packaged Inter and Roboto Mono through an injected FontProvider.
An explicit PillowOptions.font_path overrides both roles for Pillow only.
For consistent custom fonts across both backends, override the shared FontProvider.
TextLayout uses HarfBuzz shaping and fontTools cubic outlines for both renderers.
SVG contains glyph paths with accessible labels/titles, not selectable text.
Pillow uses aggdraw to rasterise the same outlines at its supersampling scale.
Unsupported glyphs raise ValueError instead of silently substituting a font.
Antialiasing and non-text primitive edges may differ between rasterisers.
Text measurements and glyph geometry are shared; raster pixels are not guaranteed identical.

Run `python examples/render_windows.py` for neutral/Aqua SVG, PNG and transparent
PNG examples in `build/windows/`. Run `./run_checks.sh` after activating the venv.
Tests cover both skins and backends, embedded chart text, small-window failure and
nested translated clipping/alpha. Visual review complements these geometry checks.

## Next increments

The [chart workbench](../guides/chart-workbench.md) now implements axes/scales,
wrapped annotations, aligned vertical panels, heatmaps, grids, measured columns,
PNG images, general vector paths and styled text spans. Secondary axes, annotation
collision avoidance and general layout constraint solving remain future work.

OS-widget backlog: toolbar/text-field/scrollbar/cursor widgets and richer button states,
followed by modern macOS and Windows styles, iOS 17-inspired and Android 14 /
Pixel-inspired shells, then GNOME. Further retro styles: System 7, Platinum,
Snow Leopard, classic Windows, Motif and Workbench. These are planned styles,
not currently shipped implementations. Aqua is an initial visual exploration.

NeoStudio retains scripted OS actions, time, surface tracking and video composites.
Submediant retains audio analysis and instrument behaviour. Both can extend Component
and WidgetSkin using the same chart and rendering infrastructure.

## Rows, text and controls

`Row(children, weights=(), gap=16)` allocates horizontal space using the same
weighted, clipped viewport rules as Column. The final child receives rounding
remainders. `TextBlock(text, font_size=16)` wraps words using renderer metrics and
fails explicitly if a word or the complete block cannot fit. This initial text
block accepts one plain-text paragraph and normalizes inter-word whitespace.
`Button(text, enabled=True)` renders declarative enabled/disabled state through
the loaded skin pack. Buttons have no event loop or click handlers.

`Desktop(windows, menu_title=...)` places `PlacedWindow(window, x, y, width,
height)` objects over a skin-coloured desktop and a static menu bar. Coordinates
are local to the desktop viewport; windows must fit and stay below the bar.
Tuple order is paint order, back to front. It does not simulate window focus,
dragging, or application menus. See `examples/render_audio_display.py`.
