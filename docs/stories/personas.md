# Unchartable personas

These personas retain names and relevant character traits from the source
projects. Their Unchartable needs below are project-specific adaptations, not
claims that the source characters already use this library. Roles describe what
they do; roles are not substitutes for their identities. These are fictional
acceptance personas, not user-interview findings.

## wayne_chung — Wayne Chung

**Borrowed identity:** Socials' fictional computer-science graduate student and
technical lecturer. Wayne is ambitious, curious, technically fluent and impatient
with needless friction. He can run ahead of his learners; explaining a subject
helps him clarify his own thinking. His delivery is conversational and slightly
dry, with occasional excitement or frustration rather than constant slang.

**Unchartable context:** Wayne prepares charts, code figures, diagrams and resolved
desktop demonstrations for lessons. He authors technical examples; Fangore owns
the reusable application integration and Pete evaluates production costs.

**Goals:** Preserve observations and literal code, make relationship diagrams
accurate, use supported APIs, and reuse portable fonts and rendering services.

**Frustrations:** Hidden aggregation, rejected repeated coordinates, altered
indentation, reversed arrows, importing internals, silent property loss and
unexplained cache behaviour. A clever figure is no use if his students cannot
read it or reproduce it.

**Success:** He can build a standalone example, explain every mark, seek between
scene snapshots deterministically and reproduce SVG/PNG output with known
fonts/options. He can measure rendering costs instead of guessing.

**Boundary:** He supplies data, teaching intent and resolved state. Unchartable
owns geometry, typography and rendering; lesson events, execution of demonstrated
programs, video scheduling and publishing remain downstream. Do not infer audio
engineering expertise from his computer-science background; equipment diagrams
use supplied domain facts.

**Story roles:** Technical figure author, software-diagram author and lecturer.
Fangore now owns the integration stories previously assigned to Wayne.

**Provenance:** Socials `docs/inspiration/wayne-chung-synthetic-lecturer.md`,
“Character bible: Wayne Chung.” This is a source character proposal, not a
formal Socials acceptance-persona registry. We adopt the English name and relevant
traits here; proposed alternate naming and unrelated biographical details are
not needed for library acceptance. Feature needs come from issues #2 and #4.

## jill — Jill McCormick

**Borrowed identity:** NeoStudio's contemporary journalist and local-news anchor.
Jill is prepared, practical, kind-hearted and composed. She explains unfamiliar
subjects in clear broadcast English, asks the obvious follow-up question and
keeps sourced facts separate from interpretation. Professionalism does not make
her bland or omniscient.

**Unchartable context:** Jill specifies and reviews charts and production graphics
for her broadcast. She needs figures that a viewer can understand on screen and
text/readouts that remain legible when composited. She is an author/reviewer of
the result, not assumed to be the person writing the renderer integration.

**Goals:** Visible units, denominators, sources and keys; consistent typography,
readable clocks/readouts and clean transparent graphics. Graphics should support
her explanation without adding claims the newsroom has not established.

**Frustrations:** Missing context, misleading emphasis, tiny labels, inconsistent
text alignment, dark fringes and stale graphics appearing after content changes.

**Success:** She can explain the graphic accurately, see the intended readout and
approve its visual presentation. Her production tooling can obtain correct pixels
without extra encoding work; that technical acceptance supports her outcome.

**Boundary:** Unchartable displays supplied information; it does not fact-check
news, generate Jill's opinions or evaluate newsroom events. Tracking, occlusion,
video editing, clocks and final audiovisual approval remain downstream.

**Story roles:** Explanatory figure author and production graphics author/reviewer.

**Provenance:** NeoStudio
`packages/n14e/tests/stories/personas.json`, persona `jill`, name
“Jill McCormick.” Production needs are adapted from issue #4 and the production
`operator_shared_graphics` story; the unnamed operator is not renamed Jill.

## alien — Preek

**Borrowed identity:** NeoStudio's broadcast-observer panelist, known by the human
approximation Preek. He is curious, analytical and literal. His extensive
knowledge of broadcasts does not supply ordinary lived-human intuition; he can
recognise a pattern while misunderstanding a convention's significance.

**Unchartable context:** Preek reads the exported chart or diagram as a viewer.
He provides a concrete test of whether the figure explains itself without the
authoring application's hidden context.

**Goals:** Explicit legends, units and denominators; relationships distinguishable
by notation as well as colour; clear separation of observations and signal flow.

**Frustrations:** A ring with an unstated denominator, a colour with no key, an
arrow whose direction depends on an unstated convention, or a static readout that
appears to describe live activity.

**Success:** He can describe what the marks actually encode from the graphic's
visible explanation. His questions reveal missing context; they do not grant him
knowledge of unseen data or private author intent.

**Boundary:** This is an indirect-user persona, not a claim that Preek writes
Python. The host supplies truthful context and the library preserves it. No
alien-specific rendering mode or invented accessibility need follows from him.

**Story roles:** Figure reader and technical reviewer; secondary beneficiary in
stories whose author is Wayne or Jill.

**Provenance:** NeoStudio
`packages/n14e/tests/stories/personas.json`, persona `alien`, name “Preek.”

## alice — Alice

**Borrowed identity:** Submediant's everyday listener, adapted there from Wiggle
Token's collector/investor. Here we preserve her current listener identity;
she does not need a wallet, asset collection or production expertise.

**Unchartable context:** Alice sees rendered song information, credits and
explanatory figures in a finished presentation. She is an indirect user.

**Goals and frustrations:** She wants readable captions and a polished,
undistracting presentation. Tiny labels, unexplained technical views and missing
context interrupt her enjoyment.

**Journey and success:** She looks at a graphic while enjoying a recording and
can understand its title, credits and basic meaning without learning studio tools.

**Boundary:** Playback, discovery, timing and content authorship remain downstream.
Her presence does not add a music-player feature to Unchartable.

**Story roles:** Audience reader; secondary beneficiary of explanatory composition.
**Provenance:** Submediant `docs/personas.md`, “Alice — everyday listener.”

## bob — Bob

**Borrowed identity:** Submediant's listener and remixer, originating in Wiggle
Token. Bob learns by listening and exploring how a recording was made; he is
not assumed to be an experienced audio engineer.

**Unchartable context:** Bob reads production diagrams and supplied measurements
to understand instruments, routes and processing stages.

**Goals and frustrations:** He needs clear signal paths, explained meters and
visible attribution. Ambiguous arrows, unexplained units and diagrams disconnected
from the represented recording obstruct learning.

**Journey and success:** He follows a supplied production graph, identifies the
stages and distinguishes observation branches from sound-carrying connections.

**Boundary:** The host supplies accurate observations, attribution and permission
information. Unchartable neither grants remix rights nor executes a new mix.

**Story roles:** Diagram reader and active technical learner, distinct from Alice's
casual enjoyment and Preek's scrutiny of unstated conventions.
**Provenance:** Submediant `docs/personas.md`, “Bob — listener and remixer.”

## wiggle_mouse — Wiggle Mouse

**Borrowed identity:** Submediant's producer and original creator, originating
in Wiggle Token. They own musical intent and create reusable sounds/compositions.

**Unchartable context:** Wiggle Mouse supplies equipment graphs, labels and
visual intent for schematics and production figures that explain their work.

**Goals and frustrations:** They want readable, intentional representations,
stable equipment identity and accurate source labels. Misleading connections,
unreadable symbols and visual changes that imply a different production get in
the way of explaining the original work.

**Journey and success:** They describe a supplied rig and review a legible diagram
whose symbols, ports and relationships preserve that description.

**Boundary:** DSP, retained audio, ownership enforcement and royalties remain
outside the renderer. This adaptation does not import every Submediant
representation family into this release.

**Story roles:** Equipment-diagram author; works alongside Wayne on the typed
relationship story, with Bob as an intended reader.
**Provenance:** Submediant `docs/personas.md`, “Wiggle Mouse — producer and original creator.”

## pete — Pete

**Borrowed identity:** Submediant's studio engineer, adapted from SpirO's producer
concerned with ordinary hardware and schedules. Engineering responsibilities are
explicit adaptations, not extra source biography.

**Unchartable context:** Pete needs repeated production graphics to render
predictably on available hardware, with reusable services and bounded memory.

**Goals and frustrations:** He wants reliable pixels, explicit buffer ownership,
measured cold/warm costs and reproducible dependencies. Avoidable encode/decode
cycles, unbounded caches and unexplained performance claims waste production time.

**Journey and success:** He benchmarks fixed and changing scenes, reuses services
and obtains frames that remain correct when the caller modifies its own copy.

**Boundary:** Unchartable supplies graphics and measurements; job scheduling,
recording, compositing and video encoding remain downstream.

**Story roles:** Production engineer; owns raw raster and rendering-efficiency outcomes.
**Provenance:** Submediant `docs/personas.md`, “Pete — studio engineer,” which
attributes the source identity to SpirO `spiro/spiro/docs/personas.md`.

## fangore — Fangore

**Borrowed identity:** Submediant's integration developer, carried from
MechaHarness's application developer concerned with durable plans and enforced
contracts.

**Unchartable context:** Fangore replaces bespoke application drawing with public
scene, typography and rendering services through explicit configuration hooks.

**Goals and frustrations:** He needs validation before encoding, node/property
errors, deterministic snapshots and portable font selection. Silent data loss,
private imports, hidden coupling and stale state make integrations fragile.

**Journey and success:** He configures services, validates inputs, checks invalid
combinations and seeks base→changed→base without accumulating prior state.
Measurement and drawing agree on the selected font and geometry.

**Boundary:** Application events and state translation belong to the host;
Unchartable owns supported rendering contracts, not application orchestration.

**Story roles:** Integration developer and rendering extender.
**Provenance:** Submediant `docs/personas.md`, “Fangore — integration developer,”
which attributes the source identity to MechaHarness
`tests/fixtures/models/personas.json`.

## taloneth — Taloneth

**Borrowed identity:** Submediant's instrument-model evaluator, adapted from
MechaHarness's ML engineer concerned with qualified validators and honest
experiments.

**Unchartable context:** Taloneth prepares comparison charts from supplied
observations and needs the rendered evidence to preserve their numerical meaning.

**Goals and frustrations:** He wants repeatable figures, explicit density
semantics and no hidden aggregation or discarded samples. Attractive smoothing
or highlights that change the underlying comparison undermine his conclusions.

**Journey and success:** He charts repeated observations, checks missing-data
breaks and compares density views while confirming selection leaves the density
calculation unchanged. Figures expose relevant units and normalisation.

**Boundary:** Unchartable does not qualify an instrument model, run experiments
or turn a metric into proof of realism. References and scientific conclusions
remain the investigator's responsibility.

**Story roles:** Scientific figure author and numerical-evidence reviewer.
**Provenance:** Submediant `docs/personas.md`, “Taloneth — instrument model evaluator,”
which attributes the source identity to MechaHarness
`tests/fixtures/models/personas.json`.

## Source and adaptation notes

Inspected 2026-12-02. These definitions are self-contained; implementation does
not require sibling checkouts. Source files may include uncommitted material.

- [Socials feature scope (#2)](https://github.com/rl337/unchartable/issues/2).
- [NeoStudio feature scope (#4)](https://github.com/rl337/unchartable/issues/4).
- Submediant `docs/personas.md` is the inspected source for the six added named
  profiles and its adaptation of Jill. Its upstream provenance is reported above;
  those upstream files were not independently re-inspected in this update.
- Submediant's updated `production-visualization.md`,
  `standard-recording-presentations.md` and `static-presentation-plates.md`
  under `docs/requirements/stories/` provide story-assignment context.
- Jill remains one persona across projects. Submediant likewise treats her as a
  presentation reviewer, not a renderer programmer or audio engineer.
- Story references use the nine stable IDs in this catalogue. Roles describe
  activities and do not replace the borrowed names.
- Other named NeoStudio characters are not imported merely to fill a role slot.
  Borrow a persona when their established traits illuminate a real user need.
