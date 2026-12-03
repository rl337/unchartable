# Native API migration

The 0.2.0 release is additive. Existing compatibility imports, service registrations
and Config hooks remain available. No removal date or deprecation warning is
introduced in this release.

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
are immutable and produce fresh document views; compatibility document objects
retain their historical interface. Compact native composition respects the
panel minimum height. Fixed canvases still reject insufficient space.

`render()` and reusable sessions now share `RenderingService` input dispatch,
including compact component height and raw Scene validation. The new Config hook
`get_resolved_scene_service_class()` is the native screen override; the existing
compatibility hook continues to delegate to it unless explicitly overridden.
Legacy adapter-specific hooks are intentionally retained.

## Adoption and retirement gates

1. Publish this additive release and verify installation of its exact artifacts.
2. Migrate one consumer path at a time on a pinned release. Compare geometry,
   captions, masks, fonts, alpha, dimensions and SVG/PNG output on representative
   inputs. Keep application-specific parsing and orchestration in the consumer.
3. Remove a consumer fallback only after its former bug fixtures pass against
   the installed package. Unit tests for fixed bugs remain even when their
   compatibility adapter is eventually removed.
4. After all known consumers use native APIs, announce a deprecation release
   with a concrete replacement and removal version. Only then add warnings.
5. Remove deprecated exports and optional compatibility bindings in the announced
   breaking release, after verifying imports and custom Config overrides.

Publishing the library does not itself establish downstream adoption. Do not
remove registrations simply because the native APIs now exist.

## Validation

`tests/test_native_composition.py` compares native and compatibility geometry and
SVG/PNG encoding, checks explicit sample/bin/mask retention, custom palettes,
constructor compatibility, injected hooks and one-shot/session parity. Existing
consumer regression fixtures remain in `tests/test_consumer_adapters.py`.
The gallery adds standalone native scientific-panel and compact-composer recipes;
no public recipe requires a consumer compatibility import.

## Additions after 0.2.0

See the [post-adoption API mappings](adoption-followup.md) for compact displays,
text fitting, signed scales, graph plans and layout policies. These are published in
[0.3.0](release-0.3.0.md); keep installed-version checks during migration.
