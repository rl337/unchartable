# Public example gallery

## Motivation and ownership

The project homepage shows the breadth of Unchartable through real rendered
examples. Chart and skin authors own example coverage; the site builder owns
navigation and reproducible asset generation.

## Requirements

- **GALLERY-01:** The landing page MUST show a rendered representative example
  for every supported chart family and link to that family's sub-page.
- **GALLERY-02:** Family sub-pages MUST explain the hierarchy of supported kinds
  and variants. Every supported chart kind MUST have its own labelled, rendered
  example with a description of what it communicates.
- **GALLERY-03:** Every new chart kind or materially distinct chart mode MUST
  include a deterministic, runnable example and a gallery entry in the same
  change. An unsupported or planned chart MUST NOT be presented as implemented.
- **GALLERY-04:** Every shipped skin, named palette, and connection skin MUST
  have a rendered gallery example. New skins MUST add their example in the same
  change. Skin comparisons SHOULD use identical observations and topology.
- **GALLERY-05:** Public site prose, labels, captions and example data MUST NOT
  mention downstream projects. Examples MUST use synthetic or redistributable
  data and state which applies.
- **GALLERY-06:** Examples MUST render through the library's configured services,
  using the shared model/layout boundary. Generated pages and assets MUST live
  under `build/`; source examples and templates MUST remain reproducible.
- **GALLERY-07:** Validation MUST detect missing core chart-kind and named-palette
  examples, broken local gallery links, and failed example renders. Each example
  MUST have meaningful alternative text and an accessible full-size asset.

## Acceptance anchors

1. `python scripts/build_site.py` builds the landing page, all family pages and
   their real SVG assets without external data or browser screenshots.
2. `tests/test_site_gallery.py` checks coverage and local page/asset links.
3. Reviewers can follow each landing-page family to its individual examples and
   compare all skins using the same data.
4. Adding a chart or skin includes its example, family placement and coverage
   update in the same change; sample outputs are inspected for legibility.

Procedure: [project-docs](../../.cursor/skills/project-docs/SKILL.md).
