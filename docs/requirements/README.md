# Requirements

Durable product and technical constraints for agents and humans.

## Requirements

| File | Topic |
|------|-------|
| [`public-api.md`](./public-api.md) | Public API and executable documentation |
| [`example-gallery.md`](./example-gallery.md) | Public chart and skin examples |
| [`svg-skin-pack.md`](./svg-skin-pack.md) | SVG Skin Pack v1 format, validation, loaders |
| [`charting-library.md`](./charting-library.md) | Python library and renderer separation |
| [`requirements-style.md`](./requirements-style.md) | How to write normative requirements |
| [`validation-and-ci.md`](./validation-and-ci.md) | `run_checks`, PR CI, `build/` |
| [`local-env.md`](./local-env.md) | `.env/` secrets and local data |
| [`engineering-practice.md`](./engineering-practice.md) | Work → Right → Practice (`ub-mode`) |

## Conventions

- One topic per file when possible.
- Prefer **must** / **should** language; assign stable IDs.
- Link architecture notes in `../architecture/` when a requirement implies structure.
- Follow `.cursor/skills/write-requirements/SKILL.md`.

Derived projects: keep these stubs or replace with product-specific requirements; do not leave product scope only in chat.

- [Skin/host contract](skin-host-contract.md): full profile, controlled state and consumer release gates.
