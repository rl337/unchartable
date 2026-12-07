# Bubble Trouble

The bundled `bubble-trouble` pack recreates June’s chamber, door, dive, bead,
plaque and badge vocabulary as original pixel artwork. Purple bubble terrain
from original Metroid’s Norfair is the main visual reference. Super Metroid’s
Bubble Mountain and Zero Mission’s bubble shaft are related references for
future green and blue variants; this pack deliberately retains purple.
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
borders retain purple terrain. The extra `frontier` state map preserves June’s
semantic names, but the old June compositor manifest is not API compatible:
June must adopt the shared loader and map its roles explicitly. Topology,
execution, motion and zoom remain host responsibilities.

All art is reproducible through `scripts/bake_bundled_skins.py`; the dedicated
baker is `unchartable.skin_pack.bubble_trouble.bake_bubble_trouble`. Bubble
terrain tiles have a 32-pixel intrinsic size. Avoid stretching square beads
into long rectangular controls when composing custom interfaces.
