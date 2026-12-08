# Consume semantic skins without project-specific painters

The candidate adds shared style resolution, measurement policies, window intents,
signed polar geometry and explicit PNG resources. These are implementations for
review, not a declaration that downstream production parity has passed. The
[contract](../requirements/consumer-skin-contract.md) records decisions from the
Socials, NeoStudio and Submediant reviews. Those three projects gate release;
BiscuitBox is exploratory.

## Style resolution

Python: `from unchartable.skin_styles import resolve_skin_styles, continuous_colour`.
Browser: import `resolveStyles`, `continuousColour`, and `syntaxAliases` from
`js/loader.js`. Pass the loaded manifest. Both return the same resolved role map;
unknown fields fail. Missing optional roles use shared defaults, never a named
skin's styling. `skin_pack_palette(pack)` supplies resolved styles to native
code figures, typed diagrams, Cartesian charts, heat maps, text blocks and numeric text.

A pack can add a partial `styles` object, for example:

```json
{
  "styles": {
    "typography": {
      "title": {"family": "serif", "size": 24},
      "code": {"size": 16, "line_height": 1.6}
    },
    "diagram": {
      "fills": {"class": "#e7cbaa", "interface": "#aacdd4"},
      "border": "#46525a", "edge_colour": "#69767c", "radius": 12
    },
    "syntax": {
      "background": "#15172e", "emphasis_background": "#242640",
      "roles": {"keyword": "#7d9de3", "string": "#9183cc"},
      "emphasis": "#ffbf4a"
    },
    "palette": {
      "regions": ["#7d9de3", "#aa8bd3"],
      "continuous": [[0, "#15172e"], [0.5, "#8790d4"], [1, "#e5e3f4"]],
      "missing": "#969ba4"
    }
  }
}
```

Typography roles are body/title/subtitle/menu/caption/source/axis/legend/diagram/
card/code/line_number. Class, interface and provider cards use `card`; flow and
signal nodes use `diagram`. Card size affects both measured bounds and drawn text.
Typed relationship lines and markers use `diagram.edge_width`, retaining semantic
dash patterns and hollow/filled marker distinctions. Fields: family, size, weight, style, line_height, fallback.
The portable families are sans-serif (Inter), monospace (Roboto Mono), and serif
(Noto Serif). The declared fallback is `["symbols"]`; code additionally checks
fixed advances and rejects incompatible glyphs. Serif supports weights 400/700;
code roles require regular upright monospace. Browser hosts await
`loadPortableFonts()` and apply the corresponding portable family strings before
measurement. An explicit `CodeFigure(font_size=...)` overrides its role default.

The native role consumers include:

| Setting | Consumer |
|---|---|
| `card` size/family/weight/style/line height | Class, interface and provider cards; measured before routing |
| `title` | Typed diagram, code, Cartesian and heatmap headings |
| `caption` | Edge labels and diagram boundary headings; Cartesian annotations |
| `axis` / `legend` | Cartesian and heatmap labels; measurement and drawing share metrics |
| `code` / `line_number` | Fixed source cells / independently measured code gutter and row spacing |
| Any typography role | `TextBlock(role=...)`; explicit font size overrides the role size |
| `diagram.selection` | Border of `DiagramNode(selected=True)`; host-owned selection does not alter topology |
| `diagram.label_background` | Measured edge-caption backing plate |
| `diagram.fills.region` | Outline regions in paired and radial layouts |
| `palette.muted` / `emphasis` | Source/caption text blocks / Cartesian annotation markers |

Single-line roles do not create extra lines: their leading is used where a layout
reserves line spacing. Browser hosts consume the same resolved roles and remain
responsible for applying them to their own text/diagram layout. A resolver result
alone is not proof that a downstream painter consumes every role.

Syntax roles are text/comment/keyword/string/number/operator/name/constant/error;
entity aliases name and punctuation aliases operator. Unknown token roles become
text. Resolution adjusts toward black or white in 1% sRGB steps until contrast
is at least 4.5:1, separately for ordinary and emphasized backgrounds. Use the
resolved `roles` and `emphasis_roles`; do not apply another contrast algorithm.
Line-number and continuation colours have corresponding emphasis variants.

Categorical palettes repeat in declared order. `continuous_colour` and
`continuousColour` use explicit domains and piecewise sRGB stops; None/null uses
the missing mask. Native Heatmap uses pack stops when `colors` is omitted;
an explicit ColorScale remains an authoritative host override. Legends use the
same resolved mapping. Semantic diagram markers/dashes remain model-owned.

## Measurements and compact stereo

`NumericValue(..., range_policy='clamp')` retains a finite raw value outside the
display domain. Its `fraction` clamps geometry; `range_state` reports under/over/
within/unavailable. This policy is permitted only on observation presentations,
not editable knobs/sliders. Peaks may independently exceed the domain. Supply
exact `formatted` text and units; a host may label a finite floor as silence.
Infinity is not an accepted measurement. Show an OVER/UNDER label using the range
state when needed; it is not inferred from a rounded displayed value.

Compose two independent strips in 48×80 using `NumericWidget` with
`presentation='segmented'`, `show_text=False`, `orientation='vertical'`,
`segments=18`, `segment_gap=1`, each 22×80 with a 4-unit gap. Place channel labels,
raw readouts and overflow indicators in the surrounding panel. Their domain is
shared, not independently normalized. Text-bearing widgets reject undersized
readouts rather than clip them.

Thresholds are inclusive lower boundaries. At domain -54..0, thresholds
`((-54, 'connected'), (-18, 'running'), (-6, 'failed'))` produce 12/4/2 fixed
zones **when those states are declared by the selected pack**, such as Bubble
Trouble. Custom packs declare their own state artwork. An unavailable required
state fails. Segment activation uses its upper fractional edge; zone colour uses
its lower domain edge. The browser accepts the same fields (flat numeric model),
and exposes `data-range-state` and `data-peak-state`.

## Exact edits

`unchartable.numeric_contract.numeric_proposal(value, minimum, maximum, step,
origin)` and browser `numericProposal` return a geometry value, exact decimal
string, integer tick string (or null for an off-grid endpoint), and endpoint.
Ties choose the higher tick. Decimal scale is bounded to 100 places. Browser
widgets accept `exact_step` and `step_origin`; input/change events also carry
`exact`, `tick`, `step`, `origin` and `endpoint`. Hosts accept/quantize/reject and
send authoritative state back. Programmatic updates remain silent.

## Controlled windows

Python `unchartable.window_contract.window_layout(manifest, state)` and browser
`windowLayout` return equivalent title/content/control/resize bounds. State has
id/title/width/height, active, presentation (normal/minimized/maximized), optional
visible_controls/enabled_controls, and resizable. Packs set `styles.window`
controls/order, side, control_size, gap, margin, title_height and minimum bounds.

`SkinWindow(state, content)` is the static Python composition. Browser
`createWindow(svg, pack, state, {onEvent})` exposes element/content/model/update/
dispose. Put host content into its clipped `content` SVG. Updates preserve those
child nodes. Close/minimize/maximize/restore are intents; maximize and restore
share the stable `window-id/maximize` control ID. Resize emits resize_input/resize
with proposed bounds; cancel commits nothing. The host owns z-order, modal
routing and accepting or rejecting commands. No window manager is embedded.

## Signed polar response

`unchartable.signed_polar.SignedPolar(samples, maximum, units, origin, clockwise)`
uses abs(value) as radius, solid positive and dashed negative paths, with an
explicit legend. Samples are (angle, value-or-None), maximum is positive, origin
is degrees, and units selects degrees/radians for supplied angles. No automatic
closure or bridge across missing samples is invented. Explicitly repeat the
endpoint to close a complete sweep. Browser `signedPolarPaths` returns equivalent
normalized paths and a negative flag; preserve that flag as dashed styling.

## Packaged PNG materials

A manifest may declare:

```json
{"resources": {"wood": {"href": "images/wood.png", "type": "image/png", "width": 64, "height": 32}}}
```

Use Python `unchartable.skin_pack.materials.PackImage('wood', fit='tile')` or
browser `createPackImage(svg, pack, 'wood', {width, height, fit:'tile'})`.
Supported fits: stretch/contain/cover/tile with clipping; alpha is preserved.
PNG must be noninterlaced 8-bit RGB/RGBA, at most 4096 per dimension, 4,194,304
pixels and 2 MiB per image. Packs allow at most 64 images and 8 MiB total.
The bytes are interpreted as sRGB channels. Both loaders check dimensions, CRC
and decompressed scanlines. Unsupported formats and missing/escaped paths fail.

Directory exports, archives, HTTP discovery and explicitly granted browser
files retain the same bytes. Browser unzip callbacks return PNG members as
Uint8Array (JSON/SVG members remain strings). Python provenance includes image
hashes; browser packs own decoded source bytes, so newly loaded packs cannot
reuse stale material data by ID. SVG `<image>` remains excluded from vector
symbols: use the explicit material component. Fonts are separately licensed
library resources, not executable pack handlers.

## Evidence and remaining acceptance

Shared tests: `test_consumer_numeric_contract.py`, `test_skin_styles.py`,
`test_pack_materials.py`, `test_window_polar_contract.py`, and the browser loader
suite. The real Chromium check covers portable fonts, controlled window commands,
over-range compact meters, PNG decode/placement and signed-polar paths.

Consumer production fixtures, full appearance migration and human screenshot
acceptance remain required. A passing shared fixture is not evidence that all
nine equipment appearances or every workstation timeline have been migrated.

Authored desktop chrome may provide `chrome.title_bar`; otherwise controlled
windows use `chrome.toolbar`. Declare `styles.window.title_background` and
`active_title_background` to match its pixels so native titles remain readable.
An optional symbol `state_group` selects a dedicated state paint table, useful
for multicolour title controls whose fills must survive hover/active states.
