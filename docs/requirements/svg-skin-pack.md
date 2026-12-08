# SVG Skin Pack v1

## Motivation

Hosts (June, BiscuitBox, Unchartable static snapshots, and third parties) need
one portable appearance format. Skins are standalone loadable artifacts whose
behaviour is pack configuration. Hosts consume packs only through loaders;
they MUST NOT reimplement chrome drawing or invent private pack formats.

Unchartable owns the normative pack and loader specification and the official
conformance validator. Anyone MAY author a conformant pack. See also
[charting-library](./charting-library.md) (renderer-independent appearance
assets) and [public-api](./public-api.md).

## Ownership

| Surface | Owner |
|---|---|
| Normative pack+loader requirements | Unchartable (`docs/requirements/`) |
| Conformance validation | Unchartable (`validate_skin_pack`) |
| Python / JS loaders | Unchartable |
| Built-in pack bake helpers | Unchartable |
| Conformant third-party packs | External authors |
| Host layout, interaction, a11y | Consuming applications |

## Requirements

- **SKIN-01:** Unchartable MUST own the normative SVG Skin Pack and loader
  specification. Downstream docs MAY link here; they MUST NOT publish a
  conflicting SoT for the same schema.
- **SKIN-02:** A skin MUST be a standalone directory or archive artifact with
  `manifest.json` and referenced resources. Directory and ZIP (including
  provisional `.skinpack`) forms MUST be semantically equivalent once archive
  support ships. Ordinary `.zip` MUST be accepted; `.skinpack` is provisional.
- **SKIN-03:** Pack behaviour MUST be expressed as configuration in the
  manifest and declarative SVG assets. Packs MUST NOT embed executable script,
  event handlers, or unexpected external fetches.
- **SKIN-04:** Manifests MUST use `schema: "svg-skin-pack/v1"` and include
  `id`, `version`, `baker`, `tokens`, `defs_href`, and `families`. Tokens MUST
  include `surface`, `ink`, `accent`, `selected`, `edge_idle`, and `edge_live`
  as six-digit hex colours. Symbol `fit` MUST be one of `stretch`,
  `nine_slice`, `tile`, or `none`.
- **SKIN-05:** Anyone MAY author a conformant pack. `baker` identifies the
  authoring tool or party; it does not grant format ownership.
- **SKIN-06:** Unchartable MUST provide `validate_skin_pack` that reports
  conformance. Validation failure MUST be decisive: a non-conformant pack
  MUST NOT be usable.
- **SKIN-07:** Loader Python and Loader JS MUST validate before use and MUST
  refuse non-conformant packs (fail fast/hard). Soft-fail, warn-and-continue,
  or partial use of a bad pack MUST NOT be offered.
- **SKIN-08:** Hosts MUST consume covered chrome appearance only through the
  loaders. Legacy `WidgetSkin.window_chrome` and `WidgetSkin.button` MUST be
  removed in the same release that introduces host loader consumption. No
  warn-and-continue deprecation train for those methods.
- **SKIN-09:** Unchartable MUST provide `bake_svg_skin_pack` that emits
  conforming packs from authoring configuration. Bake output MUST pass
  `validate_skin_pack`. The initial profile MUST include `chrome-basic`
  (`families.chrome` window and button, nine-slice where required).
- **SKIN-10:** Capability profiles MUST document required symbols and
  fallbacks. Required profiles in this train:
  - `chrome-basic` — `families.chrome` `window` + `button`
  - `biscuitbox-desktop-v1` — minimum `window` + `button` + `launcher`;
    remaining chrome symbols (`title_close`, `title_minimize`,
    `title_maximize`, `scrollbar_track`, `scrollbar_thumb`, `menu_bar`,
    `menu_item`, `text_field`, `checkbox`, `radio`, `progress`, `slider`,
    `tooltip`) are documented for later slices and MUST NOT be required yet
  - `june-bubble-trouble` — `families.chrome` window+button, `families.glyph`
    (`chamber`, `door`, `dive`, `bead`, `plaque`, `badge`), and
    `states.frontier` (`idle`, `recent`, `occupied`, `running`, `failed`)
  Flowchart packs MAY include `families.flowchart` (`process`, `decision`,
  `terminator`, `input`, `subroutine`) under any profile that already
  satisfies its chrome rules.
- **SKIN-11:** Pack-relative paths MUST reject traversal, absolute paths, and
  references that escape the package root.
- **SKIN-12:** Python instantiate MUST consume referenced SVG symbol artwork
  (geometry, colours, and supported styling). It MUST NOT reconstruct generic
  chrome primitives from tokens or select appearance by pack id. Unsupported
  SVG in referenced symbols MUST fail validation or instantiate with
  `SkinPackError` rather than silently ignoring artwork.
- **SKIN-13:** `RenderSession.metadata()` MUST include the effective pack
  manifest and content hashes of referenced resources. Identity MUST be
  path-independent: identical bytes at different locations match; same
  id/version with different resource bytes MUST differ.
- **SKIN-14:** Every validated fit mode (`stretch`, `nine_slice`, `tile`,
  `none`) MUST be realisable by Loader Python and Loader JS for declared
  symbols, or rejected at validation. Hosts MUST honour manifest
  `min_width` / `min_height` and window `content_inset` instead of contradicting
  hardcoded chrome minima.
- **SKIN-15:** A failing `ChartConfig.get_skin_pack()` MUST surface at
  `FigureService` / `FigureComposer` construction with the original
  `SkinPackError` cause. Optional DI defaults MUST NOT swallow a configured
  pack failure into `None`.

### Supported SVG subset (defs artwork)

Allowed elements: `svg`, `defs`, `symbol`, `g`, `rect`, `circle`, `ellipse`,
`path`, `line`, `polyline`, `polygon`, `use` (same-document `#id` only).
Allowed paints: `none` or six-digit hex (`currentColor` is rejected).
Transforms: `translate` / `scale` only. Path data must record as M/L/C/Q/Z
after `fontTools` parsing (arcs OK). Rejected (non-exhaustive): `text`,
`image`, `foreignObject`, `script`, `style`, filters, masks, clip paths,
gradients, patterns, animation elements, event-handler attributes, external
`http(s)` hrefs.

## Acceptance anchors

1. A hand-authored mini pack and a baked Aqua/neutral `chrome-basic` pack both
   pass `validate_skin_pack`; mutating required fields or symbol ids fails
   validation and causes `load_skin_pack` to raise.
2. `bake_svg_skin_pack` writes `manifest.json` + `skin-defs.svg` under the
   output directory with `schema: "svg-skin-pack/v1"`.
3. Requirements and the `svg-skin-pack` skill stay aligned; gallery/public-API
   docs update when host consumption lands.
4. `./run_checks.sh` covers validator and bake fixtures.
5. Magenta-circle symbol mutation changes Python SVG and Pillow output
   (directory + archive); pack-id-only changes with identical resources do not.
6. Invalid configured packs fail `inject(FigureService)` with `SkinPackError`
   cause for SVG and Pillow configs.

## Out of scope (remaining)

- In-browser Unchartable layout/window management.
- Requiring every family in every pack.
- Pixel-perfect OS clones.
- Folding chart `Skin`, `ConnectionSkin`, or `NodeShape` into the pack format
  (separate concerns until explicitly revised).
- Full Bubble Trouble chamber art / interaction (pack ships geometric glyph
  stubs + frontier paints; replace defs without renaming keys).
- Remaining `biscuitbox-desktop-v1` chrome symbols beyond window/button/launcher.
- Bundled ZIP unzip inside the JS loader (hosts may pass `options.unzip`).

## Open defaults (non-blocking)

| Topic | Default until revised |
|---|---|
| WidgetSkin naming | Option C: pack authoring uses `SkinPackConfig`; chart-token helpers may keep `WidgetSkin` / `palette_skin` without chrome methods |
| JS loader delivery | ES module source under the Unchartable repo |
| Release train | Breaking 0.4.x train; document in CHANGELOG |

Procedure: [svg-skin-pack skill](../../.cursor/skills/svg-skin-pack/SKILL.md),
[write-requirements](../../.cursor/skills/write-requirements/SKILL.md).

## Complete desktop/instrument extension

The additive `desktop-instruments-v1` profile requires the full catalogue and
state tables in `skin_pack/catalogue.py`; see [host contract](skin-host-contract.md).
State-specific artwork uses `state_symbols: {state: symbol_id}`. Unsupported
attributes fail; `vector-effect="non-scaling-stroke"` is supported. `none` uses
intrinsic dimensions; tiles retain their intrinsic size and clip partial edges.
The browser and Python runtimes share these rules. Legacy partial profiles
remain available but are not complete desktop/instrument packs.

An optional symbol `state_group` MUST name an existing manifest state table.
Both runtimes MUST use that table instead of the family table when supplied,
including state-symbol rendering. This allows authored multicolour chrome to
retain its fills while declaring stroke-only state paints. Unknown groups fail
validation. Tile rendering MUST select the requested state symbol.

Controlled windows MUST use optional `chrome.title_bar` artwork when present,
falling back to `chrome.toolbar`. `styles.window.title_background` and
`active_title_background` declare six-digit title background colours for text
contrast; defaults use the matching chrome state fill or palette canvas.
Python and browser window titles MUST achieve at least 4.5:1 against that declared
colour. Pack authors MUST keep the declaration consistent with title artwork.
Inactive windows use inactive control artwork; disabled controls remain disabled.
A failed browser window update MUST preserve the previous model and content.
