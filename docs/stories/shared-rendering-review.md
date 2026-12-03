# Shared rendering story review

Date: 2026-12-02. Documentation review only; feature and regression implementation
remain pending.

## Independent reviewer input manifest

- Repository HEAD: `ccf57a5ceade75ff4ed67243d475773b99743621`.
- Working documents: `docs/stories/README.md`, `personas.md`,
  `shared-rendering-release.md`, and `docs/architecture/README.md`.
- Repository instructions and relevant requirements.
- Permitted issue sources: `https://github.com/rl337/unchartable/issues/1`
  through `/4`.
- Downstream source paths enumerated in `personas.md`.
- Fresh reviewer context had no author conversation or prior verdicts; it was
  asked for read-only coverage, provenance and acceptance review.

## Findings and resolutions

| Location | Severity/type | Evidence and counterexample | Resolution |
|---|---|---|---|
| `compare_category_shares` | Low / source coverage | Issue #2 calls for muted remainders; saturated remainder arcs could satisfy the draft. | Accepted: added explicit muted skin-coordinated remainder acceptance and fixture checks. |
| `reuse_reproducible_rendering_services` | Low / validation | Issue #4 requires repeated-snapshot benchmarks; direct-render-only benchmarks could miss adapter costs. | Accepted: added repeated resolved base→changed→base snapshots to the benchmark matrix. |

Reviewer found no material coverage blocker and judged the package sufficient
for a cold implementation agent. Both corrections are narrow acceptance additions;
no second independent review was performed. Author checks verified six persona
IDs, twelve complete story records, valid primary-persona references and local
Markdown links. Project metadata validation passed. Runtime tests were not run
for this documentation-only change; no bug-regression pass is claimed.

## Named-persona correction

The earlier review covered the role-based draft. Following user clarification,
the catalogue now retains Wayne Chung, Jill McCormick and Preek from inspected
source material, with explicit Unchartable adaptations. Story references and
narratives were updated. That revision has author consistency checks only; the
earlier independent verdict is not evidence of review of the named-persona text.

## Submediant named-persona update

Re-read Submediant `docs/personas.md` and updated story assignments on 2026-12-02.
Added Alice, Bob, Wiggle Mouse, Pete, Fangore and Taloneth with local needs and
explicit source provenance. Reassigned integration, numerical-comparison and
production-efficiency stories; added equipment-author and reader participation.
Wayne retains technical teaching; Jill remains presentation author/reviewer.
Story IDs, feature scope and regression gates are unchanged. Author consistency
checks cover the nine-persona revision; it has not had a new independent review.

## First four implementation chunks

A fresh-context, read-only review found six actionable issues: bubble areas
changed when highlights were enabled; bubble key radius differed from the plot;
ring minimum thickness excluded gaps; generated viewport bars ignored opacity;
supplied variable fonts silently clamped unavailable weights; and the density
key endpoint was more opaque than peak density. All six were corrected with
regression coverage. Scatter adapter modes now share one GaussianScatter model,
including ordinary bubbles. Review covered implementation and acceptance
evidence; release-wide consumer adoption and performance remain pending.

## Final four chunks: independent review and resolutions

The reviewer manifest comprised the final five stories in
`shared-rendering-release.md`, public API/adapter documentation, new display,
indicator, typed-diagram, code-figure and session modules and their focused tests,
plus the local reference diagram/text implementations. Review was read-only and
used no author conversation or prior verdict. A second fresh reviewer checked
the resulting contracts and code.

Accepted findings and resolutions:

- Vertical typed edges could not place captions. Added rotated, measured labels
  in clear vertical spans and both-backend regression coverage.
- Session metadata included object addresses and omitted Cartesian chart skins.
  Replaced addresses with stable class/configuration identities; included actual
  chart/figure skins and tested both equivalence and invalidation.
- Pointer miter joins exceeded advertised bounds. Used shared round-joined
  polygon geometry, keeping the tip anchored and bounds conservative.
- Parallelogram endpoints used the surrounding rectangle. Anchors now intersect
  the visible sloping boundary, with exact endpoint regression assertions.
- Custom font configuration/selections were absent from external cache metadata.
  Added provider `identity()` and explicit/previously used font-selection digests,
  tested switching custom roles between packaged faces after invalidation.
- Valid large code figures encountered the raw-scene node budget only in sessions.
  Aligned high-level rendering with the convenience API's model/layout limits;
  raw scenes and resolved snapshots retain their validation/resource boundaries.
  Added an exact 12,070-character regression and a separate raw-scene budget test.

No finding was rejected. Release publication and downstream package verification
remain separate gates, not claims made by these implementation checks.
