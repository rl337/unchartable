# Consumer shim retirement review

## Review input

Base commit: `49f35e1b6d937af67fe53a5476839454dfad25dc`.
The fresh reviewer received repository instructions, the current diff, explicit
native fixture/service-wiring tests, `docs/guides/native-api-migration.md`, and
issues [#8](https://github.com/rl337/unchartable/issues/8),
[#9](https://github.com/rl337/unchartable/issues/9), and
[#10](https://github.com/rl337/unchartable/issues/10). No author chat was supplied.
Scope: remove all three shims from source, retain native APIs/regressions,
commit/push, and do not publish a package.

## Findings and resolution

| Finding | Resolution |
|---|---|
| Remaining studio example imports removed `studio_graph` | Accepted: retired the obsolete application-dependent example; native graph examples remain. |
| Requirements source-clarification paragraph describes deleted adapter tests | Accepted: updated factual coverage description to native panel, graph and resolved-scene regressions; normative requirements are unchanged. |

The reviewer independently passed seven composition/service tests and ten
consumer/region regression tests and imported all 49 package modules. No
additional runtime defects were found. The reviewer did not independently
qualify a built wheel.

## Validation

The author ran the full project checks: 415 tests and 144 gallery examples passed.
Focused sibling-checkout checks using this source passed: Socials 19 Python tests,
NeoStudio 16 graphics cases, and Submediant one report-adoption test, four report
chart tests and one symbol-catalogue test. These runs did not modify dependency
pins or install into consumer environments. They do not replace packaged-candidate
consumer qualification, production AV review or the retained-equipment proof
required before the next release. Socials publication/deployment evidence remains
a release gate documented in the migration guide.
