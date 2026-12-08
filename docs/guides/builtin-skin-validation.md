# Validate bundled skins

Run `python scripts/check_builtin_skins.py`, or use `python scripts/run_checks.py`
for the complete Python/JavaScript suite. The dedicated validator runs first in
the shared entrypoint on every CI platform and against installed-wheel resources
when the distribution suite runs outside the checkout.

The reviewed inventory is `tests/fixtures/builtin-skin-profiles.json`. Adding or
changing a built-in pack requires an explicit inventory change. Catalogue IDs,
profiles and on-disk pack directories must agree; changing a manifest to a smaller
profile cannot hide incomplete coverage.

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
- Decide whether the three limited-profile packs should remain explicitly limited
  or be upgraded to the desktop/instrument vocabulary. They currently pass only
  their declared profiles; this report does not certify them as full OS skins.
- Keep mobile parity outside the current desktop release claim.

The full suite also tests exact proposals, state isolation, styles, routing and
resource loading. These shared renderer tests complement per-pack checks rather
than being repeated for every resource file.

BiscuitBox is excluded from the release inventory, rather than being a limited
bundled skin. The release contains 14 packs: 11 full and three limited profiles.
