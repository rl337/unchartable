# SVG Skin Pack v1 — browser loader (MVP)

Framework-independent ES module for June, BiscuitBox, and other hosts.

```js
import { loadPack, createInstance, SkinPackError } from './loader.js';

const pack = await loadPack('https://example.com/skins/neutral/');
const svg = document.querySelector('svg');
const windowChrome = createInstance(svg, pack, 'chrome', 'window', {
  width: 640,
  height: 480,
});
windowChrome.resize(800, 600);
```

- Directory URLs work in this MVP.
- ZIP/File requires `loadPack(file, { unzip })` with a host-supplied unzip that
  returns a `{ relativePath: text }` map (keeps dependencies out of the core).
- Non-conformant packs throw `SkinPackError` and must not be used.

Normative requirements: `docs/requirements/svg-skin-pack.md`.

## Complete desktop/instrument resources

Export `studio-digital` or `studio-analogue` with `python -m unchartable.skin_pack`.
Both implement `desktop-instruments-v1`. Use the `--browser-runtime` option to
copy this distribution's matching `loader.js` and `widgets.js` together.
`createWidget` in widgets.js is a controlled adapter: events propose values,
and `update(model)` applies authoritative host state without emitting events.
See `demo.html` and `docs/guides/external-desktop-skins.md`.

Run `npm ci && npm test` here. Release CI requires these DOM tests alongside
Python checks; `UNCHARTABLE_BROWSER_TESTS=1 python scripts/run_checks.py` runs
both from the repository root. These DOM checks do not replace browser visual
review or downstream application migration fixtures.
