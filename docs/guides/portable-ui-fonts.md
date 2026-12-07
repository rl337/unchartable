# Portable UI fonts

Python uses packaged Inter, Roboto Mono and Noto Serif, with Noto Sans Symbols 2 as an
explicit UI-symbol fallback. Monospace and serif text also fall back to Inter for arrows
and other symbols. No system font lookup is used. Symbol fallback faces remain
upright regular even inside bold or italic text; the primary text face retains
its requested style.

Coverage includes disclosure triangles `▸ ▾ ▴ ◂`, arrows, ticks/crosses,
checkboxes, transport symbols and common keyboard modifiers. The exact tested
set lives in `tests/test_portable_ui_fonts.py`; this is not a promise of all
Unicode or emoji coverage. Unsupported characters still fail explicitly.

`export_skin_library(destination)` exports the same nine font files and their
licenses beside `js/` and `skins/`. Browser hosts must load them before laying
out or measuring text:

```javascript
import {loadPortableFonts, portableSans, portableMono, portableSerif} from './js/loader.js';
await loadPortableFonts(); // resolves the neighbouring fonts/ directory
// Apply portableSans, portableMono or portableSerif to host-owned text; widgets use portableSans.
```

The browser loads fonts from your exported static library, not a public CDN.
`loadPortableFonts(baseURL)` also accepts an explicit font directory URL. It
rejects font-load failures; retain its result and call `dispose()` if needed.

## Verification

`npm test` in `js/svg-skin-pack` runs the DOM suite with `linkedom` installed.
That does not validate browser font loading or rasterisation. The separate real
Chromium check is:

```sh
python -m unchartable.skin_pack --library build/font-verification
cd js/svg-skin-pack
npm ci
npx playwright-core install --with-deps chromium
node browser-font-check.mjs ../../build/font-verification
```

It checks all complete bundled skins, all three font families, successful font loading,
and Chrome's actual glyph-font assignments (including the packaged symbol
fallback), then saves a screenshot. CI runs this on Linux. Python tests check
font cmaps, regular/bold/italic shaping and SVG/Pillow rendering across skins.
A local Chromium launch may be blocked by application sandbox permissions;
that failure must not be reported as a browser pass.

Noto Serif supplies regular, bold, italic and bold italic (weights 400/700). Other serif weights fail explicitly. Manifest typography roles choose these portable families; code stays upright regular monospace. Font files and their licences are shipped together.
