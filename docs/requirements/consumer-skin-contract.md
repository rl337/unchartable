# Consumer skin contract

This resolves the Socials, NeoStudio and Submediant reviews on issue #17.
Requirements agreement is distinct from implementation and visual acceptance.
BiscuitBox is an exploratory consumer, not a release sign-off gate.

## Ownership and precedence

- **CON-01:** Application data, relationship types, topology, missingness, exact
  text, source offsets, units, clocks, domains and authoritative state MUST remain
  host-owned. Packs MUST NOT alter these to obtain a decorative effect.
- **CON-02:** Explicit semantic notation wins over decoration: inheritance and
  aggregation/composition markers, observation dashes, paired dotted boundaries,
  signed polar lobes and fixed threshold zones MUST survive pack swaps. Explicit
  host appearance overrides win over pack roles; pack roles win over documented
  shared defaults. Unknown required capabilities fail, rather than choose another
  skin. Fonts may cause relayout; valid attachments and readable bounds, rather
  than unchanged coordinates, are required.

## Shared style roles

- **CON-03:** The shared style vocabulary MUST cover diagram shapes/cards,
  compartments, regions, ordered region colours, labels/backgrounds, selection,
  borders/widths/radii and connector/marker paint. Routing and relationship types
  are never style fields. Legend paint MUST match resolved marks.
- **CON-04:** Typography MUST define body, title, subtitle, menu, caption/source,
  axis/legend, diagram/card, code and line-number roles with portable families,
  ordered fallback, size, weight/style and line height. Font resource bytes MUST
  contribute to provenance. Browser hosts MUST await font/image readiness.
  User-specified code size overrides the pack default. Code MUST retain fixed
  advances, tabs, whitespace, source order and blank lines; proportional fallback
  MUST fail for unsupported code glyphs. Source token styles MUST NOT alter metrics.
- **CON-05:** Syntax roles MUST include text, comment, keyword, string, number,
  operator, name, constant and error; punctuation aliases operator and entity
  aliases name. Unknown tokenizer roles resolve to visible text. Line emphasis,
  line numbers and continuation indicators have independent paint. Resolved text
  MUST have contrast >=4.5:1 on both ordinary and emphasized backgrounds. Python
  and browser MUST share the resolution algorithm; host tokenizers remain separate.
- **CON-06:** Palettes MUST preserve categorical order, cycle on exhaustion,
  declare region colours, continuous stops, missing-data paint and emphasis.
  Continuous interpolation is piecewise sRGB between ordered stops using a
  model-supplied domain; missing values never become zero. Optional absent roles
  resolve to documented deterministic defaults, not another named skin.

## Controls and observations

- **CON-07:** Numeric edit proposals MUST carry an exact recoverable step index
  with decimal step/origin when supplied. Ties select the higher tick, including
  negative values. Endpoints are explicit proposals even when off-grid. Geometry
  may use binary floats; host validation/quantization remains authoritative.
  Log controls map position logarithmically but snap on the declared value grid.
- **CON-08:** Measurement domains describe display extent, not validity bounds.
  Finite below/above-domain values and peaks MUST remain representable with raw
  value and exact text intact. Explicit clamp policy affects geometry only;
  under/over/unavailable states remain distinct. Silence is host-formatted data,
  never inferred from a floor value. No hidden decay or peak-hold clock is allowed.
- **CON-09:** Threshold boundaries are inclusive lower bounds. Segment zone paint
  is selected by each segment's lower domain edge, independently of measured
  value. A segment activates when its upper fractional edge is <= display fraction.
  Whole-meter alarm tint is separate. Independent peaks use the same display domain.
- **CON-10:** Compact meter strips MUST compose into a 48x80 stereo view with two
  independent 18-cell channels, shared scale and separate missingness/peaks.
  Text-bearing controls MUST measure exact readouts/labels and report required size
  or reject overflow, never silently truncate or abbreviate. Seven-segment output
  retains explicit unsupported-character/capacity rejection.
- **CON-11:** Signed polar plots use radius abs(value), solid positive paths and
  dashed negative paths; explicit angular units/origin/direction and missing gaps
  MUST survive skin changes. Hosts calculate samples and choose radial domain.

## Windows and materials

- **CON-12:** Window models MUST expose stable IDs, active/focus state,
  normal/minimized/maximized presentation, enabled/visible controls and explicit
  bounds/minima/insets. Close/minimize/maximize/restore and resize propose intents;
  hosts own acceptance, authoritative bounds, z-order and modal policy. Programmatic
  updates emit no proposals. Packs own control order, geometry, hit regions and
  state artwork. Disabled/cancelled interactions MUST NOT commit commands.
- **CON-13:** Packaged PNG materials are the first raster capability; JPEG/SVG
  images, external image URLs and executable resources are not implied. The
  capability MUST validate PNG dimensions/pixel and byte budgets, alpha, resource
  paths and decoding, retain sRGB colour/alpha, define stretch/contain/cover/tile
  clipping, and include resource bytes in identity. Directory, ZIP, Python SVG/PNG
  and browser paths MUST consume identical authored bytes. Unsupported encodings
  MUST be rejected explicitly; authored-material parity still
  requires the consumer fixtures.

## Release acceptance

**CON-14:** Socials, NeoStudio and Submediant MUST qualify one immutable candidate
and then the published wheel. Required fixtures are the reviews' diagram/code/
scientific scenes, unmodified workstation/sidebar/terminal scenes, and exact
numeric/stereo/recursive equipment/signed-polar/material fixtures. Compare semantic
state and geometry separately from documented raster tolerances. Actual browser
screenshots and human visual review are required; DOM tests alone are insufficient.
Existing painters remain until their actual appearance parity passes.

Mobile OS parity, editor-wide Socials reskinning, new decorative effects and code
Unicode expansion are outside this release. No mobile parity is advertised.

Procedure: [skin workflow](../../.cursor/skills/svg-skin-pack/SKILL.md).
