# Agent guide

This repository is **Unchartable**, a Python general-purpose charting library being migrated from an SVG prototype. Chart semantics and layout must be independent of output renderers.

## Before you change anything

1. Read this file and `.cursor/rules/` (always-apply rules first).
2. Check `docs/requirements/` for any constraints that already exist.
3. Keep changes focused and preserve the shared conventions imported from project-template.

## Project scope

Read `docs/requirements/charting-library.md` before changing chart models or renderer boundaries. The existing `chart.py` and `svg.py` are legacy prototype code, not the finished library API.

Cursor skills are canonical; keep matching `.agents/skills/` copies identical. pyiv is required for renderer and service wiring via Config hooks and constructor injection. Domain data remains injector-agnostic. Docker is optional.

Validation: activate `.venv`, then run `./run_checks.sh` for chart behaviour and metadata checks. Generated artifacts belong under `build/`.

For remote GitHub operations, prefer the GitHub plugin over `gh`. Use the
`github-plugin` skill; ordinary local Git work still uses `git`.

## Where things live

| Kind | Location |
|------|----------|
| Always-on guidance | `.cursor/rules/*.mdc` with `alwaysApply: true` |
| Opt-in / stack guidance | `.cursor/rules/*.mdc` with `alwaysApply: false` (e.g. DI-first) |
| Repeatable workflows | `.cursor/skills/<name>/SKILL.md` |
| Product / tech requirements | `docs/requirements/` |
| Non-normative research | `docs/inspiration/` (REQ-04 — not authority) |
| Architecture notes | `docs/architecture/` |
| Why these skills exist | `docs/meta/COMMON-THREADS.md` |
| Editor defaults | `.vscode/`, `.editorconfig` |
| Secrets / local env | `.env/` only (gitignored + dockerignored; see `env-secrets`) |

## Skills (condensed from other projects)

| Skill | Use when |
|-------|----------|
| `github-plugin` | Remote GitHub operations and publishing local commits |
| `di-config-ownership` | Settings/provider knobs in pyiv DI projects |
| `project-docs` | Writing or syncing `docs/` + README |
| `data-driven-tests` | Fixture matrices instead of clone tests |
| `user-stories` | Acceptance stories tied to validation |
| `write-requirements` | Normative MUST/SHOULD under `docs/requirements/` |
| `svg-skin-pack` | Bake/validate/load SVG Skin Pack v1 artifacts |
| `docker-dev-workflow` | Reproducible CLI/tests via Docker |
| `ub-mode` | `/ub-mode` — Make it Work → Right → Practice (see also `work-right-practice` rule) |
| `skill-eval-gate` | Before/after/no-skill evals before promoting a skill revision |
| `fresh-context-review` | Independent spec review with no author-context leakage |

## Writing new meta

- **Rules** — short, enforceable, one concern per file. Use `alwaysApply: true` sparingly.
- **Skills** — procedural “how to do X” with clear trigger descriptions in frontmatter.
- **Requirements** — durable decisions and constraints (must/should), not chat notes. Follow `write-requirements` and `docs/requirements/requirements-style.md`.
- **Requirements → skills** — when requirements are added or change, create or update `.cursor/skills/` in the same effort (see `.cursor/rules/requirements-skills-sync.mdc`).

## Do not

- Commit anything under `.env/` (except the tracked `.env/README.md`), or put secrets anywhere else in the tree.
- Introduce application frameworks without a library requirement.
- Delete or hollow out `AGENTS.md`, `.cursor/`, or `docs/requirements/` when deriving a new project — adapt them instead.
- Copy project-specific pipelines wholesale (game domain, film pipeline, encyclopedia ingest) into this template — keep those in the product repos.
