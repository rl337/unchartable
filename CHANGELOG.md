# Changelog

## Unreleased — skin contract candidate

- Complete Studio Digital/Analogue qualification with distinct console and physical-instrument artwork, authored states, title bars and square resize grips.
- Differentiate Flowchart Basic, VS Code and LM Studio through drafting, square code-workspace and rounded violet chrome; document intentional palette siblings.
- Preserve authored title/control state colours and stable pointer targets; bound per-instance SVG definitions to their referenced artwork.

- Add a five-window interactive desktop gallery with state-preserving skin selection and per-skin Chromium captures.
- Preserve browser title clipping through repaints, align vertical pointer mapping with typography, and keep active titles and code emphasis marks readable.

- Upgrade neutral, aqua and flowchart-basic to full desktop/instrument coverage, preserving legacy chrome.
- Consume shared Socials card leading, title typography, selection, caption background, radial fills and code gutter metrics; apply Cartesian and TextBlock typography roles.

- Exclude the provisional BiscuitBox skin from bundled resources, discovery and release archives.

- Gate built-in profiles with a CI compliance report and actual-size control sheets; correct squashed title-control artwork in ten packs and their bakers.

- Honour exact decimal keyboard steps and preserve unavailable/disabled compact indicator artwork.

- Apply diagram edge widths to typed relationship strokes/markers and card typography to class/interface/provider measurement and drawing.

- Resolve semantic styles in Python/browser, with portable serif typography, syntax contrast, diagram roles and continuous scales.
- Add exact decimal edit proposals, clamped observation domains, fixed segment zones and compact stereo composition.
- Add controlled window intents/layout, signed polar geometry and bounded packaged PNG materials.
- Require release sign-off from Socials, NeoStudio and Submediant; BiscuitBox remains exploratory.

- Retain a 32×32 bubble grid with flat three-tone shading and painted highlights.
- Ship portable UI-symbol fonts and browser font-loading helpers.
- Fix Windows file-URL discovery and deterministic UTF-8/LF pack baking.
- Keep shared diagram/typography/syntax roles and browser visual acceptance open.
- Dim continuous Bubble Trouble wallpaper, add subtly translucent window panes,
  and distinguish the active window with a light-purple title band.
- Add varied hollow bubble terrain, nucleus-position knobs, bubble meters,
  mechanical window frames and quiet text surfaces to Bubble Trouble.
- Recreate Bubble Trouble with original pixel bubble artwork, complete desktop and
  instrument resources, June glyph/frontier names, terrain, and an OS example.

- Reject ignored SVG attributes; preserve symbol transforms/opacity and inherited paint.
- Validate browser artwork, isolate resource IDs and state, and dispose owned definitions.
- Add complete digital/analogue external packs and controlled widget snapshots/adapters.
- Package browser runtime with the wheel and export standalone packs.
- Track three-consumer release acceptance and remaining equipment migration explicitly.


## Unreleased — planned 0.4.0

- Remove the Socials, Submediant and NeoStudio compatibility modules, root
  exports and consumer-named Config hooks after native API migration. This is a
  breaking source change; published 0.3.0 remains unchanged.
- Keep native models, palettes, graph/symbol metadata, resolved scenes and
  regression fixtures. See [replacement mappings](docs/guides/native-api-migration.md).
- Add SVG Skin Pack v1 (SKIN-01…SKIN-11): normative requirements, `SkinPackConfig`,
  fail-fast `validate_skin_pack` / `load_skin_pack` (directory + ZIP/`.skinpack`),
  `bake_svg_skin_pack` for `chrome`, `flowchart`, and stub `glyph` families,
  packaged packs (`neutral`, `aqua`, `flowchart-basic`, `bubble-trouble`,
  `biscuitbox-desktop`), and Python instantiate for Window/Button chrome.
  Profiles: `chrome-basic`, `biscuitbox-desktop-v1` (window+button+launcher;
  remaining chrome symbols documented), `june-bubble-trouble` (glyph +
  `states.frontier`; legacy baker profile; bundled Bubble Trouble now uses desktop-instruments-v1).
  **Breaking:** remove `WidgetSkin.window_chrome` / `button`; hosts consume
  chrome only via skin packs (`ChartConfig.get_skin_pack()`). JS loader MVP
  at `js/svg-skin-pack/`. Follow-on: remaining BiscuitBox
  chrome symbols; JS ZIP extraction remains a host-supplied callback.
- Harden SVG Skin Pack v1: reject all event-handler attrs / `foreignObject` /
  `javascript:` in defs (Python + JS); refuse non-positive nine-slice edge/
  corner in JS; fix nine-slice corner notches and edge-stroke grids; drop baked
  `Button` placeholder text; resolve archive members under unpack root
  (Windows-safe). Ship skin-pack fixture SVGs and JS loader in the sdist.
- SVG Skin Pack fidelity (SKIN-12…SKIN-15): Python instantiate consumes authored
  symbol artwork (supported SVG subset; fail-hard on unsupported); remove
  pack-id appearance branches; include pack manifest + resource hashes in
  `RenderSession.metadata()`; honour fit modes / minima / insets; require
  `SkinPack` on `FigureService` / `FigureComposer` so invalid configured packs
  fail at construction. Distinctive `external_signal` fixture + cross-backend
  regressions (issues #14/#15; NeoStudio PR #6).
- Skin pack follow-up: nine-slice windows overlay clipped `chrome-window` title
  artwork; reject cyclic `<use>` with `SkinPackError`; apply group opacity once;
  reject `currentColor` paints at validation.
- Skin pack title overlay: clip to fixed `content_inset.top`; require intrinsic
  height for nine_slice+inset at validation (Python+JS); instance-unique JS
  clipPaths cleaned on dispose; validate paints/transforms on `<use>` itself.
- No package release or tag accompanies this cleanup.

## 0.3.0 — 2026-12-02

- Compact waveform, spectrum and segmented mono/stereo meters.
- Horizontal text fitting, RGBA displays and bounded alpha reconstruction.
- Diverging/symmetric-log scales, ink-measured category labels and per-bar colours.
- Measured graph plans, four symbol anchors and catalogue identity.
- Cycles, groups within regions, four directions and bounded network layout.
- Correct divider orientation, paired dotted boundaries and deployment routing.
- 420 checks and 144 executable gallery examples; downstream source review approved.

## 0.2.0

Native composition, scientific panels, typed diagrams, code figures, screen
widgets and rendering sessions. See docs/guides/release-0.2.0.md.

## 0.1.0

Initial development release:

- Renderer-independent Cartesian, radial and scientific charts.
- Directed diagrams, schematic symbols and coordinated connection skins.
- Composed figures, grids, windows and SVG/optional PNG output.
- A unified `render()` API, executable Python documentation and example gallery.
- Packaged fonts, explicit dependency-injection hooks and MIT licensing.

### Bundled skin discovery

- Add ordered Python/browser SkinRegistry sources, bundled ID resolution and explicit builtin: selection.
- Bundle NeoStudio desktop/application appearances and all four Socials palettes with their full series colours.
- Export a self-contained browser skin library and discover project-owned directory, file-URL and HTTP catalogues.
