# Native consumer integrations

Application-specific compatibility adapters have been removed from current source
for the planned 0.4.0 release. Published 0.3.0 still contains them; no new package
has been released for this cleanup.

See [native API migration](native-api-migration.md) for the complete removed
surface, replacement map, Config hooks and consumer qualification gates.

Use `Chart` and radial models for observations, `ScientificPanels` for explicit
sample/bin/mask data, `TypedDiagram` or `DirectedGraph` for topology, and
`create_render_session().snapshots` for resolved screen documents.
`FigureComposer` and `CompositionOptions` control captions and compact dimensions;
`palette_skin` and `PaletteSkin` provide native styling. Consumer applications
retain schema parsing, audio traversal, event/timeline evaluation and compositing.

Runnable native examples include `examples/render_audio_graphs.py` and the
standalone gallery recipes.
Original consumer input documents remain in `tests/fixtures/consumers` with native
model snapshots in `tests/native_regression_models.py` for regression coverage.
