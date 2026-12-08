# Shared skin and host contract

This extends [SVG Skin Pack](svg-skin-pack.md) and issue [#17](https://github.com/rl337/unchartable/issues/17).
A complete appearance vocabulary and a complete application are different contracts.

| Responsibility | Owner |
|---|---|
| Manifest, validation, assets, shared layout, value mapping, generic event proposals | Unchartable |
| Domain values/units, DSP, timestamps, OS events, application commands, authorization | Host |
| Appearance, declared supported variants and state resources | Pack author |

## Requirements

- **HOST-01:** Production desktop/instrument packs MUST declare `desktop-instruments-v1`, with every chrome and instrument part enumerated in `skin_pack/catalogue.py`. Partial legacy profiles MUST NOT be represented as complete packs. Required variants MUST fail explicitly when absent.
- **HOST-02:** Both loaders MUST reject unsupported artwork, missing references, duplicate IDs, scripts, external resources, invalid sizes and recursion. Unsupported attributes MUST NOT silently change meaning. SVG image elements remain outside the vector subset. Explicit manifest PNG resources use the separate bounded material capability described in CON-13; unsupported image encodings fail rather than substitute generic chrome.
- **HOST-03:** Instance state and resource namespaces MUST be isolated. Replacing bytes under the same pack ID MUST not reuse old definitions. Disposing an instance MUST remove its owned definitions. Programmatic updates MUST emit no user events.
- **HOST-04:** Numeric values, bounds, units, exact text and missingness MUST remain host data. Linear/log mapping changes geometry only. Editable controls MUST propose semantic values with stable IDs; the host accepts/rejects and supplies authoritative state. Read-only/disabled suppress edits without suppressing external updates.
- **HOST-05:** Static output MUST use deterministic supplied state. Browser events MUST distinguish input/change and activation/press/release/cancel. Focus and keyboard accessibility belong to the generic adapter; packs MUST remain declarative.
- **HOST-06:** Shared observations, charts, diagrams and connectors MUST reuse existing native geometry; skin resources MUST NOT normalize measurements, invent samples, alter topology, or turn meters into progress bars.
- **HOST-07:** A release MUST ship complete digital and analogue packs as installed resources, exportable directories/ZIPs and matching browser modules. Consumers MUST obtain the browser runtime from the same installed distribution, not a separately pinned raw URL.
- **HOST-08:** The Socials, NeoStudio and Submediant consumer branches MUST qualify the same immutable candidate before release. After publication they MUST pin the exact published version and recheck the wheel. Existing painters MUST remain until their actual migration fixtures pass; token or catalogue coverage alone is insufficient.

## OS vocabulary

Desktop, taskbar, dock, launcher; window/dialog/panel/group; close/minimize/maximize/restore/resize; menu bar/item/separator; toolbar/status bar/tooltip; tab/tab panel; list/item/tree expander/table header/cell; selection/focus; text field/area/caret/pointer; scrollbar track/thumb/arrow; splitter; checkbox/radio/toggle; progress. These share controls and layouts with instruments.

## Consumer acceptance

| Branch | Required evidence |
|---|---|
| Socials #4 | Pack injection, error propagation, text context, chart palettes and existing fallback policy |
| NeoStudio #6 | SVG/Pillow panels, placement/opacity, pack/source provenance and cache invalidation; production scene-selection remains a host integration gate |
| Submediant #6 | External directory/ZIP, measurement immutability, distinct channel values, equipment/report contexts; each legacy equipment appearance requires migration parity |
| BiscuitBox (exploratory; non-gating) | Preserve integration where practical; requirements are not mature enough for release sign-off |

## Acceptance anchors

`tests/test_skin_widget_contract.py`, `tests/test_skin_pack_fidelity.py`, browser `loader.test.js`, `examples/desktop_skin_gallery.py` and downstream qualification tests. Geometry/state assertions are separate from raster tolerances and production media approval.

Procedure: [skin workflow](../../.cursor/skills/svg-skin-pack/SKILL.md).

## Discovery and independent ownership

- **HOST-09:** Python and browser stubs MUST discover bundled skins automatically and accept ordered host-configured search sources. Python MUST accept local paths, file URLs and HTTP(S); browser hosts MUST use HTTP(S) or explicitly granted local file/directory access.
- **HOST-10:** HTTP discovery MUST use `svg-skin-catalog/v1` with `skins` entries containing stable `id` and relative `href`. Duplicate IDs within a source, escaping paths and mismatched manifest IDs MUST fail. Additional sources take precedence in order, then bundled resources; `builtin:ID` MUST explicitly bypass external sources.
- **HOST-11:** Bundled resources MUST include the NeoStudio desktop/application appearances and all four Socials palettes. Palette resources MUST retain canvas/text/grid and all six series colours. Exported browser libraries MUST preserve runtime/catalogue relative layout.

See [discovery usage and source precedence](../guides/skin-discovery.md).

Consumer review decisions and additional acceptance requirements: [consumer skin contract](consumer-skin-contract.md).
