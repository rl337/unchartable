---
name: svg-skin-pack
description: >-
  Author, bake, validate, or load SVG Skin Pack v1 artifacts. Use when changing
  skin packs, chrome appearance, WidgetSkin chrome methods, bake_svg_skin_pack,
  validate_skin_pack, load_skin_pack, nine-slice symbols, skin pack manifests,
  Loader Python/JS, or June/BiscuitBox skin consumption.
---

# SVG Skin Pack workflow

Normative constraints: [svg-skin-pack.md](../../../docs/requirements/svg-skin-pack.md)
(SKIN-01 … SKIN-11).

## Checklist

1. **One format** — packs use `schema: "svg-skin-pack/v1"` only; no host-private schemas.
2. **Artifact** — directory (or ZIP/`.skinpack` when supported) with `manifest.json` + `defs_href` resources.
3. **Config, not code** — skin behaviour lives in manifest tokens/fit/insets/states; no scripts in packs.
4. **Validate hard** — call `validate_skin_pack`; on failure the pack is unusable. Loaders must refuse bad packs. Validation must cover the supported SVG subset and fit-mode prerequisites (`tile` needs intrinsic; nine-slice needs pieces).
5. **Bake** — use `bake_svg_skin_pack` / `SkinPackConfig` for Unchartable-authored packs; bake output must validate. Prefer `title_fill=` over pack-id appearance branches.
6. **Instantiate artwork** — Python chrome MUST place authored symbols (SKIN-12); no token-only redraw / `_title_fill(pack.id)`.
7. **Identity** — session metadata includes manifest + resource hashes (SKIN-13).
8. **DI** — `FigureService` / `FigureComposer` require `SkinPack`; failing `get_skin_pack()` must not become `None` (SKIN-15).
9. **Hosts** — consume via Loader Python or Loader JS only; do not restore `window_chrome` / `button`. Honour pack minima and insets (SKIN-14).
10. **Profiles / families** — bake with `families=` / `profile=` as needed:
   - `chrome-basic` → chrome window+button
   - `biscuitbox-desktop-v1` → chrome window+button+launcher (document remaining symbols; do not require them yet)
   - `june-bubble-trouble` → chrome + glyph + `states.frontier` (stub glyphs OK)
   - flowchart → add `flowchart` family (`process`…`subroutine`)
11. **Docs** — update requirements, this skill, CHANGELOG, and public API notes in the same change when contracts move.
12. **Tests** — conformance fixtures, magenta-circle mutation, identity, DI fail-hard, distinctive external pack; run `./run_checks.sh`.

## Anti-patterns

- Soft-fail / warn-and-continue on non-conformant packs.
- Subclassing chrome drawing instead of shipping or selecting a pack.
- Dual SoT requirements in June/BiscuitBox that conflict with Unchartable.
- Embedding skin logic in host compositors when the loader already covers the symbol.
- Expanding `biscuitbox-desktop-v1` required symbols without a deliberate profile revision.
- Optional `skin_pack: SkinPack = None` on injected figure services (swallows provider errors).
- Silently ignoring unsupported SVG while redrawing generic chrome.

## Complete desktop/instrument releases

Follow [skin-host-contract.md](../../../docs/requirements/skin-host-contract.md), HOST-01–08.
Use desktop-instruments-v1 for production complete packs; preserve explicit legacy
partial profiles. Bake and render both complete packs, export ZIPs and installed
browser modules, and run Python plus DOM behavior tests. Copy runtime JS into
package data and assert byte equality. Test exact values/missingness, controlled
proposals, state restoration, per-instance IDs, disposal and changed resource bytes.
Qualify all four consumers at one immutable SHA before an exact PyPI pin. Record
remaining widget migration acceptance explicitly; catalogue coverage does not
authorize deleting consumer painters.
