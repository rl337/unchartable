# Release 0.2.0

This additive release expands the shared rendering model and exposes the native
APIs needed to move applications off compatibility shims.

- Native measured figure composition and immutable scientific panels preserve
  captions, explicit bins, missing masks, shared markers and supplied shares.
- Typed class, injection, signal and flow diagrams include relationships, groups
  and paired/radial regions.
- Literal code figures support token styles, wrapping, emphasis and columns.
- Seven-segment readouts, pointers, carets, resolved screen snapshots and bounded
  reusable rendering sessions share the SVG and Pillow geometry pipeline.
- Category-share rings, Gaussian density and annotations expose previously
  consumer-specific visual requirements as general library models.
- Regression coverage includes compact single panels, straight-alpha output,
  supplied state isolation and native/compatibility equivalence.
- The public gallery grows from 76 to 91 examples across seven families, adding
  static desktops, terminal scrolling, mobile snapshots, rich text, embedded
  images, vector paths, scientific panels, numeric axes and typography.

The [capability inventory](../reference/rendering-capabilities.md) maps supported
rendering families to executable recipes. The [migration guide](native-api-migration.md)
explains replacement APIs and the evidence required before retiring adapters.

Existing compatibility exports and Config hooks remain supported. Applications
must verify their pinned release before removing local fallbacks. Static screen
rendering does not include OS events, application execution or a video encoder.

## Independent review

A fresh, read-only review used baseline
`b5ff976072b696de353f2bfb0433ef6b39303568`, the native migration guide, this release
note, the capability inventory, native composition/panel/dispatch changes,
compatibility adapters, gallery generator and regression tests. No conversation
history or external sources were supplied.

| Finding | Resolution |
|---|---|
| Reusable-session constructor gained a required argument | Accepted: the added dispatch dependency is optional for direct callers; six-argument construction has a regression test. |
| Bare components bypassed custom figure render hooks | Accepted: normalized figures pass through the existing render hook; a regression test checks the call. |
| Session metadata and rendering referenced distinct service instances | Accepted: public session fields alias dispatch-owned services; the existing cache invalidation test verifies changed output. |

The final focused review found no remaining issues in its scope and confirmed
91 gallery entries, seven families, valid inventory links and public API names.
Full checks and distribution verification are separate release gates.
