# Changelog

## Unreleased — planned 0.4.0

- Remove the Socials, Submediant and NeoStudio compatibility modules, root
  exports and consumer-named Config hooks after native API migration. This is a
  breaking source change; published 0.3.0 remains unchanged.
- Keep native models, palettes, graph/symbol metadata, resolved scenes and
  regression fixtures. See [replacement mappings](docs/guides/native-api-migration.md).
- Add SVG Skin Pack v1 (SKIN-01…SKIN-11): normative requirements, `SkinPackConfig`,
  fail-fast `validate_skin_pack` / `load_skin_pack` (directory + ZIP/`.skinpack`),
  `bake_svg_skin_pack` for `chrome-basic`, packaged `neutral`/`aqua` packs, and
  Python instantiate for Window/Button chrome. **Breaking:** remove
  `WidgetSkin.window_chrome` / `button`; hosts consume chrome only via skin packs
  (`ChartConfig.get_skin_pack()`). JS loader MVP lives at `js/svg-skin-pack/`.
  Follow-ons: richer BiscuitBox profile, Bubble Trouble family, fuller ZIP JS unzip.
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
