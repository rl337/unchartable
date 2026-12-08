# Built-in skin validation

Unchartable owns the bundled-pack validator and its fixtures.

- **BSV-01:** CI MUST validate every shipped pack against the reviewed inventory of IDs and profiles. Missing packs, extra packs, duplicate catalogue IDs and unreviewed profile changes MUST fail. A limited profile MUST NOT be reported as desktop/instrument coverage.
- **BSV-02:** Validation MUST exercise directory/ZIP equivalence, supported artwork rendering in SVG and PNG, portable typography, resolved syntax contrast, and full-profile missing-versus-zero indicators. Reports MUST identify the pack, check and resource hashes.
- **BSV-03:** Full-profile title controls MUST retain square coordinate systems and intrinsic geometry in square host bounds. Validation MUST render close/minimize/maximize/restore at 20×20 in normal, hover, pressed, focused, disabled, active and inactive states. Invisible controls MUST fail. At least four control pixels MUST reach 3:1 contrast against the resolved canvas in the actual-size fixture. Bakers MUST retain these constraints.
- **BSV-04:** CI MUST retain reports and actual-size control sheets on failure as well as success. A passing automated report MUST NOT imply production-scene or human visual acceptance; those remain CON-14 gates.

- **BSV-05:** Every release-bundled skin MUST provide `desktop-instruments-v1`. Legacy IDs MUST retain their window/button geometry and optional flowchart symbols when upgraded. BiscuitBox desktop artwork MUST NOT be bundled in this release.
- **BSV-06:** Socials style coverage MUST test rendered changes, including card metrics, edge width, label background, selection, radial fills, code gutter metrics and shared text roles. Measurement and rendering MUST use the same resolved typography.

Acceptance anchors: `scripts/check_builtin_skins.py`, `tests/test_builtin_skin_compliance.py`, `tests/fixtures/builtin-skin-profiles.json`, the browser fixture and the shared checks entrypoint.

Procedure: [skin workflow](../../.cursor/skills/svg-skin-pack/SKILL.md).
