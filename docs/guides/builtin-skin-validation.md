# Validate bundled skins

Run `python scripts/check_builtin_skins.py`, or use `python scripts/run_checks.py`
for the complete Python/JavaScript suite. The dedicated validator runs first in
the shared entrypoint on every CI platform and against installed-wheel resources
when the distribution suite runs outside the checkout.

The reviewed inventory is `tests/fixtures/builtin-skin-profiles.json`. Adding or
changing a built-in pack requires an explicit inventory change. Catalogue IDs,
profiles and on-disk pack directories must agree; changing a manifest or inventory to a smaller
profile cannot hide incomplete coverage. Every bundled release pack must use the
full desktop/instrument profile.

The validator checks schema/capabilities, every declared appearance in SVG/PNG,
directory/ZIP resource equality, portable typography and syntax contrast. Full
profiles additionally check title-control geometry and all seven declared control
states at 20×20 (including a minimum visible-contrast check), plus rendered missing-versus-zero indicator distinction.

`build/skin-compliance/report.json` contains per-pack results, failures, resource
hashes and render counts. Adjacent `*-controls.png` files show the actual 20-pixel
controls on each resolved canvas colour. CI uploads these files even after a
failure. Browser CI also renders the complete-profile controls at actual size and
puts each dark/light widget sample on its resolved background.

A pass means the listed automated checks passed. It is not a claim that every
styling field has a consumer mutation test or that every production scene has
been reviewed. Finish those checks before declaring complete replacement.

## Remaining work toward full acceptance

- Review the control sheets and browser captures for legibility and appearance.
- Qualify unmodified NeoStudio workstation scenes, Socials production diagrams/code,
  and Submediant equipment scenes against the same immutable candidate.
- Expand automated checks whenever these reviews expose a missing invariant.
- Keep mobile parity outside the current desktop release claim.

The full suite also tests exact proposals, state isolation, styles, routing and
resource loading. These shared renderer tests complement per-pack checks rather
than being repeated for every resource file.

BiscuitBox is excluded from the release inventory, rather than being a limited
bundled skin. The release contains 14 packs, all with the full `desktop-instruments-v1` profile.

## Completed release batches

Batch 1 upgrades `neutral`, `aqua` and `flowchart-basic` without replacing their
original chrome or flowchart artwork. A repeatable baker test verifies preserved
symbols/insets and deterministic rebaking. The reviewed inventory requires the
full desktop/instrument vocabulary for all bundled packs.

Batch 2 covers `benthic`, `skittles`, `watercolor` and `dusk`. Shared native
consumers apply card size/leading, title fonts, selection borders, edge widths,
caption backgrounds, radial fills, line-number size/leading, Cartesian
axis/legend/title metrics and text roles. Mutation tests compare actual SVG/PNG
output. These tests complement the syntax contrast, palette and routing tests;
they do not replace downstream production acceptance.

`DiagramNode(selected=True)` uses `diagram.selection` for its border without
changing topology or geometry. Edge labels use `typography.caption` and
`diagram.label_background`; their shaped bounds remain routing obstacles.
`TextBlock(role='source')` (or any defined typography role) uses that role's
portable font and line spacing. An explicit `font_size` wins over the pack size.
Code line-number typography is independent of the fixed source-cell metrics;
the gutter and row height grow to accommodate it without altering the source.

## Interactive desktop comparison

The built site includes `skin-playground.html`, linked from the skin gallery.
Serve `build/site` over HTTP after `python scripts/build_site.py`. The selector
swaps all 14 packs on the same five-window workspace, retaining numeric values,
window positions, open/minimized state and active selection. Reset restores the
fixed fixture. Title bars drag; window controls and resize grips propose actions
to the page's host model. The gain control updates an independent observer.

The scene covers filesystem chrome, tables, syntax text, diagram cards and
connectors, an explicit-domain plot, palette swatches, controls and independent
stereo/missing/zero indicators. It uses only the public browser runtime and
pack resources. CI's real Chromium job cycles every skin, checks state retention,
exercises controls and saves a screenshot per pack. The browser fixture is
`js/svg-skin-pack/browser-playground-check.mjs`; screenshots remain review evidence,
not an automatic declaration of production parity.

Batch 3 covers `neostudio-macos`, `neostudio-linux`, `neostudio-vscode` and
`neostudio-lm-studio`: authored title bars, OS control placement, traffic-light
colour preservation, matching restore artwork and inactive/disabled states.
Batch 4 covers `bubble-trouble`: active purple/inactive green title bars,
contrast-safe titles, square resize artwork, bounded terrain tiles and a dimmed
native bubble wallpaper. Its existing 32-pixel detailed, flat-colour bubble
artwork and red-nucleus control pointers are retained. The gallery lets the
skin's translucent centre show through rather than adding a solid content fill.

Regression coverage checks both runtime state-group handling, failed browser
repaint rollback, maximize/restore, title contrast and bubble tile bounds.
These batches still require consumer review of the immutable release candidate.

Batch 5 qualifies `studio-digital` and `studio-analogue`. Digital uses chamfered
console panels, octagonal encoders, square lamps and a cyan technical grid.
Analogue uses cream scale plates, fluted brown knobs, thin needles, rounded
readouts and a restrained wood-coloured desktop. Both include authored title
bars, square resize grips, complete state art and reproducible resource baking.
Their scalar models, units and event contracts remain shared.

See [skin identity guide](skin-identities.md) for the distinction between
intentional palette siblings and separate artwork identities. Regression probes
remove colour literals before comparing important shapes; this detects accidental
geometry clones without pretending that every palette needs a new widget model.
