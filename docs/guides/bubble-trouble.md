# Bubble Trouble

The bundled `bubble-trouble` pack recreates June’s chamber, door, dive, bead,
plaque and badge vocabulary as original pixel artwork. Purple bubble terrain
from original Metroid’s Norfair is the main visual reference. Super Metroid’s
Bubble Mountain and Zero Mission’s bubble shaft are related references for
green cavities alongside the original purple walls. The supplied references
also inform the small bubble meters, red nuclei and mechanical border blocks.
No game sprites are included.

The pack implements `desktop-instruments-v1`, plus `glyph`, `flowchart` and
`terrain` families. It is discovered with `load_skin_pack("bubble-trouble")`
and by the browser registry through the bundled catalogue. Export it with
`export_skin_pack` to use the same resources in downstream applications.

Run `PYTHONPATH=src python examples/bubble_trouble_desktop.py` to produce an
SVG and Pillow PNG desktop in `build/bubble-trouble/`. This is a static OS
simulation, with file browser, terminal, instrument controls and execution
view. Text, layout, values and commands belong to the host. No terminal
command or displayed application is executed by the example.

## June vocabulary

| State | Bubble appearance |
| --- | --- |
| idle | Purple |
| recent | Teal |
| occupied | Lavender |
| running | Amber |
| failed | Red |

State symbols preserve multiple solid shading tones. Standard selected and
focused controls use blue; unavailable controls use grey. Window nine-slice
borders use metal blocks and pipes, with quiet solid title bands. The extra `frontier` state map preserves June’s
semantic names, but the old June compositor manifest is not API compatible:
June must adopt the shared loader and map its roles explicitly. Topology,
execution, motion and zoom remain host responsibilities.

All art is reproducible through `scripts/bake_bundled_skins.py`; the dedicated
baker is `unchartable.skin_pack.bubble_trouble.bake_bubble_trouble`. Bubble
terrain tiles have a 128-pixel intrinsic size and several cell sizes. Avoid stretching square beads
into long rectangular controls when composing custom interfaces.

## Revised desktop composition

The example mixes three deterministic bubble arrangements, including green
vacuoles with occasional red-orange nuclei. Meter columns contain two bubble
cells; the host assigns green, amber and red bands and leaves unlit cells dark.
The example composes these cells directly from `instrument.segment`; the generic
numeric widget's whole-value threshold behaviour is unchanged.

Knobs use the existing rotary artwork contract: `instrument.knob` is the hollow
bubble and `instrument.dial_pointer` contains only an off-centre red nucleus.
The host rotates that artwork around the bubble centre according to the value.
There is no line needle, and unavailable values omit the directional nucleus.

Titles, button labels and readouts use quiet solid surfaces. Bubble ornament
stays in terrain and borders outside the text area. The desktop example shows
minimise, maximise and close symbols plus a resize grip. These are static
rendered affordances, not implemented window-management interactions. Mobile
hosts should omit desktop controls; OS-specific policy across other skins is
not changed by this artwork revision.

The latest desktop uses continuous wallpaper at 42% opacity over the dark
canvas. Window centres are 90% opaque, so only a faint trace of the wallpaper
shows through; text and controls remain fully opaque. `chrome.title_bar` offers
a green normal state and light-purple active state. The example host selects
the active window and uses dark title ink on the light active band.

Bubbles use at most a 32-by-32 logical pixel grid, twice the original
16-by-16 resolution along each axis. Larger bubbles retain visible stepped
contours, flat three-tone membranes and hard painted specular highlights; smaller
bubbles use their native resolution. Deep cavities retain strong local contrast
while the desktop wallpaper stays dimmed for readable window content.
The example knobs use 124-pixel bounds, displaying each logical pixel at
roughly four screen pixels.
