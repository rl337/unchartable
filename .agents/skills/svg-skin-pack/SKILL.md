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
4. **Validate hard** — call `validate_skin_pack`; on failure the pack is unusable. Loaders must refuse bad packs.
5. **Bake** — use `bake_svg_skin_pack` / `SkinPackConfig` for Unchartable-authored packs; bake output must validate.
6. **Hosts** — consume via Loader Python or Loader JS only; do not restore `window_chrome` / `button`.
7. **Profiles / families** — bake with `families=` / `profile=` as needed:
   - `chrome-basic` → chrome window+button
   - `biscuitbox-desktop-v1` → chrome window+button+launcher (document remaining symbols; do not require them yet)
   - `june-bubble-trouble` → chrome + glyph + `states.frontier` (stub glyphs OK)
   - flowchart → add `flowchart` family (`process`…`subroutine`)
8. **Docs** — update requirements, this skill, CHANGELOG, and public API notes in the same change when contracts move.
9. **Tests** — add conformance fixtures for success and hard-fail cases; run `./run_checks.sh`.

## Anti-patterns

- Soft-fail / warn-and-continue on non-conformant packs.
- Subclassing chrome drawing instead of shipping or selecting a pack.
- Dual SoT requirements in June/BiscuitBox that conflict with Unchartable.
- Embedding skin logic in host compositors when the loader already covers the symbol.
- Expanding `biscuitbox-desktop-v1` required symbols without a deliberate profile revision.
