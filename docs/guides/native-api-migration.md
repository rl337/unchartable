# Native API migration

The current source removes the application-specific shims for the planned
**0.4.0** breaking release. No package is published by this cleanup; installed
**0.3.0 retains the old imports and hooks**. Native APIs shipped in 0.3.0 remain.

Removal requests: [Submediant #8](https://github.com/rl337/unchartable/issues/8),
[Socials #9](https://github.com/rl337/unchartable/issues/9), and
[NeoStudio #10](https://github.com/rl337/unchartable/issues/10).
The maintainer confirmed all three migrations before authorizing source removal.
Submediant's issue comment records published commit `a408ff2`; NeoStudio records
`4555896`. The Socials issue body still describes a local migration, so its
published/deployed evidence and candidate consumer tests remain a release gate.

## Removed imports and hooks

- `unchartable.compat`, `socials_adapter`, `socials_panels`, `submediant_adapter`,
  `submediant_graph`, and `neostudio_adapter` modules.
- Root exports `SocialsChartService`, `SocialsPanelService`, `socials_chart`,
  `socials_panels`, `socials_skin`, `socials_diagram`, `SubmediantDiagramService`,
  `submediant_skin`, `studio_graph`, `component_graph`, `NeoStudioSceneService`.
- Config hooks `get_socials_service_class`, `get_socials_panel_service_class`,
  `get_submediant_service_class`, and `get_neostudio_service_class`.

Use `get_figure_composer_class()` and `get_resolved_scene_service_class()` for
native service overrides. `ResolvedSceneService` is registered directly; it no
longer depends on an alias. Use `palette_skin()` or `PaletteSkin` for styling.
Applications own input parsing, domain traversal and palette-object decoding.

## Replacement map

| Existing integration | Native replacement | Translation retained by the application |
|---|---|---|
| Table/settings chart adapter | `Chart`, radial models, `GaussianScatter`, `FigureComposer` | Table parsing, selected columns, user settings and preset names |
| Scientific-panel document adapter | `ScientificPanels`, `ScientificPanel`, `PanelSeries`, `PanelScale`, `PanelMarker` | Versioned document decoding and application schema |
| Typed diagram document adapter | `TypedDiagram` and typed nodes/edges/groups/regions | Browser document aliases and editor state |
| Resolved screen compatibility service | `ResolvedSceneService` through `create_render_session().snapshots` | Application events and resolved snapshot state |
| Studio object graph adapter | `DirectedGraph`, symbols, `GraphNode`, `GraphPort`, `GraphEdge` | Traversing instruments, rooms, mixers and application-specific identities |

`FigureComposer.layout(model, CompositionOptions(...))` returns a Scene.
`FigureComposer.render(...)` returns encoded bytes. Native options use explicit
width/height, caption side, compact policy and annotations rather than application
preset dictionaries. Configure it with `get_figure_composer_class()`.
`AnnotatedFigure` delegates to the same composition implementation.

Scientific panel inputs retain explicit sample positions and bin edges. A null
observation remains missing, supplied percentage shares must sum to 100, and
heatmaps keep their scales, masks and shared marker coordinates. They are not
interchangeable with normalized `PanelChart` inputs. Native panel collections
are immutable and produce fresh document views. Compact native composition respects the
panel minimum height. Fixed canvases still reject insufficient space.

`render()` and reusable sessions now share `RenderingService` input dispatch,
including compact component height and raw Scene validation. The Config hook
`get_resolved_scene_service_class()` configures native snapshots directly.

## Adoption and retirement gates

Before publishing 0.4.0, verify consumer native integrations against the packaged
candidate, including the retained equipment/rendering proofs requested in #8–#10.
Record deployed Socials migration evidence, announce the breaking removal version,
and update exact consumer dependency pins only after package qualification.
The maintainer explicitly authorized removing the shims from source now without
an intermediate warning release. This does not establish consumer qualification
against an unpublished future package.

## Validation

`tests/test_native_composition.py` checks sample/bin/mask retention, custom
palettes, injected composition hooks and one-shot/session parity.
`tests/test_native_service_wiring.py` verifies removal and native snapshot injection.
`tests/test_consumer_adapters.py` retains native panel and resolved-scene bug
regressions; `tests/native_regression_models.py` contains explicit native snapshots
of the original consumer fixtures. Original documents remain for provenance.
Deployment routing, two-microphone distance labels and four-anchor checks remain.
The gallery uses native APIs throughout.

## Additions after 0.2.0

See the [post-adoption API mappings](adoption-followup.md) for compact displays,
text fitting, signed scales, graph plans and layout policies. These are published in
[0.3.0](release-0.3.0.md); keep installed-version checks during migration.
