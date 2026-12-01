---
name: project-docs
description: >-
  Create and maintain project documentation under docs/ and keep README short.
  Use when writing, updating, restructuring, or reviewing docs; syncing README;
  architecture notes; guides; reference pages; or docs/requirements/.
---

# Project docs

`docs/` is the source of truth. `README.md` stays a short entry surface.

## Layout (adapt names to the stack)

```text
docs/
  index.md           # TOC / home (optional but preferred)
  architecture/      # or architecture.md — design and boundaries
  guides/            # task-oriented how-tos
  reference/         # stable contracts (CLI, API, types)
  requirements/      # normative MUST/SHOULD
  inspiration/       # non-normative research (REQ-04); not authority
  adr/               # decision records (optional)

README.md            # pitch, install/quick start, links into docs/
AGENTS.md            # agent entry — link skills/rules, do not duplicate long guides
```

| Audience | Location |
|----------|----------|
| Maintainer agents | `.cursor/skills/`, `.cursor/rules/` |
| Humans + agents (product truth) | `docs/` |
| Downstream consumers (libraries) | optional `agent-skills/` kept in sync with public APIs |

## Workflow

```text
Docs task:
- [ ] 1. Audience + type (guide / reference / architecture / requirement / ADR)
- [ ] 2. Read current code + existing docs
- [ ] 3. Create or update the page (kebab-case filenames)
- [ ] 4. Update docs/index.md TOC if needed
- [ ] 5. Touch README only if the entry surface changed
- [ ] 6. Verify commands, paths, and env names against the repo
```

After public behavior changes: update `docs/reference/` (or requirements) first, then guides, then architecture if the design shifted. Do not invent APIs — read the code.

## Writing rules

- Lead with what the reader can do, then how.
- Use real module/CLI paths.
- No secrets in examples; point at `.env/` + tracked examples instead.
- Prefer relative links inside `docs/`.

## Unchartable migration checklist

When documenting or implementing the charting migration:

1. Read `docs/requirements/charting-library.md` (CHART-01–CHART-03).
2. Keep Python chart semantics and layout independent of output backends.
3. Inspect the relevant socials implementation; record ported and deferred
   capabilities without claiming unimplemented compatibility.
4. Update requirements and public API documentation together with behaviour
   tests when a capability is implemented. Distinguish planned API from shipped API.

## Public gallery maintenance

For chart types, chart modes, skins, palettes, or website changes, follow
`docs/requirements/example-gallery.md` (GALLERY-01–GALLERY-07):

1. Inventory supported models, modes and skins before changing coverage.
2. Add deterministic examples in `examples/site_gallery.py` in the same change
   as each new chart kind, materially distinct mode, named palette or skin.
3. Place each example on its family page; include a representative rendered
   example and family link on the homepage. Keep public copy and sample labels
   independent of downstream project names.
4. Use identical data for skin comparisons, real library rendering and pyiv
   Config hooks. Keep generated files under `build/site/`.
5. Extend coverage checks in `tests/test_site_gallery.py`; run
   `./run_checks.sh` and `python scripts/build_site.py`. Inspect rendered examples
   for clipped labels, unreadable contrast and incorrect scales.
6. Check navigation, descriptive alt text, full-size SVG links and source access.

This gallery procedure's isolated before/after/no-skill evaluation is unverified;
repository checks establish example coverage, not agent-skill efficacy.

## Public API and doctests

Follow `docs/requirements/public-api.md` (API-01–API-07) when changing public
chart APIs or their documentation:

1. Keep the recommended surface in `docs/reference/public-api.md` explicit.
   Preserve existing exports; use `render()` for beginner examples and explain
   Config/service hooks separately.
2. Write docstrings alongside definitions: parameters/defaults, units and input
   shapes, return types, validation errors and important limits. Include a
   complete rendering doctest for each chart constructor/helper.
3. Add a self-contained `.rst` recipe under `docs/reference/charts/` for every
   gallery entry. Include installation, imports/data, rendering, saving under
   `build/`, format selection and common errors. Do not assume prior page state.
4. Generate reference pages from docstrings and recipe pages/previews from the
   tested recipe itself. Update `scripts/api_documents.py`'s API index when the
   recommended public surface grows.
5. Run `./run_checks.sh`: it discovers package doctests and every recipe, checks
   documentation coverage, and validates generated local links. Inspect the
   chart result as well as test outcomes. Do not claim isolated skill efficacy
   from these repository checks.
