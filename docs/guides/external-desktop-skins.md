# Use an external desktop or instrument skin

`studio-digital` and `studio-analogue` implement `desktop-instruments-v1`: 41 desktop parts and 24 instrument parts. Export either from the installed distribution:

```sh
python -m unchartable.skin_pack studio-digital build/digital.zip --browser-runtime build/browser-runtime
python -m unchartable.skin_pack studio-analogue build/analogue
```

Serve the directory over HTTP and import `loader.js` / `widgets.js` from the exported runtime. ZIP loading in JavaScript requires a host-supplied `unzip` callback returning pack-relative text files. Do not download a loader from another commit.

```python
from unchartable import Figure, NumericValue, NumericWidget, PillowChartConfig, render, load_skin_pack

class Config(PillowChartConfig):
    def get_skin_pack(self):
        return load_skin_pack('build/digital.zip')

model = NumericValue(-3.25, -60, 0, .25, 'dB', '-3.250')
image = render(Figure(NumericWidget('gain', model, 'knob', 'Gain'), 240, 220), config=Config)
```

Use `SkinSymbol(family, name, state)` for appearance parts, `SkinPanel` around an existing component, `SkinControl` for command/boolean/choice snapshots and `NumericWidget` for field/stepper/slider/knob/meter/segmented/gauge/indicator snapshots. `ChoiceValue` uses stable IDs. `NumericValue(None, ...)` is unavailable, not zero. Modes are interactive, readonly and disabled. Static Python never executes application commands.

Browser `createWidget(svg, pack, model, {onEvent})` proposes `{type,id,value}`. Numeric models declare `kind: 'numeric'`, presentation, minimum, maximum, step, value, units, optional formatted text and mode. The host owns acceptance and calls `update(model)` on each observer. Updates emit no proposals. The fixture in `js/svg-skin-pack/demo.html` demonstrates this loop.

## Issue #17 mapping and remaining acceptance

| Requirement | API or composition | Qualification still required |
|---|---|---|
| W01 | NumericValue + NumericWidget / createWidget | Full text-entry and detent interaction |
| W02 | ChoiceValue + SkinControl; JS choice keyboard proposals | Dropdown popup, radio group, segmented and rotary selection behaviour |
| W03–W04 | SkinControl, authored state symbols, browser events | End-to-end host command wiring |
| W05 | TextBlock, SevenSegmentDisplay, exact numeric text | Full font/layout matrix per consumer |
| W06–W09 | NumericWidget meter/segmented/gauge/indicator, peaks/threshold state selection | Spatial multiband thresholds and all browser peak/sweep cases |
| W10 | Grid/Row with separate NumericValues sharing declared bounds | Consumer stereo migration fixtures |
| W11–W13 | CompactWaveform, CompactSpectrum, native charts/polar APIs inside SkinPanel | Browser chart consumption and polar missingness policy |
| W14 | SkinPanel, Window, Grid, Row, Column | All production nested equipment fixtures |
| W15–W16 | Existing symbol/anchor/graph/connection APIs plus socket/plug resources | Pack-authored connection skins and connection-intent adapter |
| W17 | ImageView/native image primitives inside image_frame | Packaged bitmap/texture support is not in the SVG subset |
| W18 | Existing figure annotations/legends plus legend_swatch | Complete host labels and metadata |

The new packs provide a usable shared appearance set. This does **not** certify removal of Atomcore, LED City, Guitar, Amp, Mixer, Drum Machine, Bass, Navy or Diagnostic painters. The table is an explicit migration gate; do not mark issue #17 complete from the desktop screenshot.

Run `python examples/desktop_skin_gallery.py` for matching desktop/instrument SVG and PNG snapshots plus ZIP exports. Pack artwork is declarative; edits to geometry/paint affect rendering. Unsupported SVG attributes are errors. State overrides apply declared fill/stroke paints to the instance; `state_symbols` selects a distinct symbol when a colour change is insufficient.
