# Unchartable

![Unchartable](site/branding/unchartable-masthead.png)

Python charts, diagrams and composed figures with shared layout for SVG and PNG.
Supports Cartesian and radial charts, scientific views, routed schematics,
coordinated skins and static window compositions. Licensed under MIT.

[Chart gallery](https://rl337.org/unchartable/) ·
[API reference](https://rl337.org/unchartable/api.html) ·
[Changelog](CHANGELOG.md)

## Install

Requires Python 3.11 or later. This initial release is not yet published;
install the current source:

```sh
python -m pip install "git+https://github.com/rl337/unchartable.git"
```

For PNG, include the optional Pillow backend:

```sh
python -m pip install "unchartable[pillow] @ git+https://github.com/rl337/unchartable.git"
```

## Render and save

```python
from pathlib import Path
from unchartable import Chart, Series, render

chart = Chart(
    ('Q1', 'Q2', 'Q3'),
    (Series('Revenue', (12, 18, 15)), Series('Costs', (8, 10, 9))),
    title='Quarterly comparison',
    y_label='USD thousands',
)
Path('build').mkdir(exist_ok=True)
Path('build/comparison.svg').write_bytes(render(chart).data)
```

`render()` also accepts pies, heatmaps, diagrams and explicit `Figure` canvases.
For PNG, import `PillowChartConfig`, pass `config=PillowChartConfig` to `render`,
and save the bytes as `.png`. A filename never chooses the renderer.

Every [chart recipe](docs/reference/charts/) includes installation, imports,
synthetic data, rendering, saving and common errors on one page. Use
`python -m pydoc unchartable.Chart` for detailed installed-package help.

## Customise

Chart data and layout are independent of output backends. Subclass `ChartConfig`
(or `PillowChartConfig`) to supply skins, fonts or renderer implementations through
constructor injection. See the [public API contract](docs/reference/public-api.md)
for configuration examples, supported types and compatibility boundaries.

Fonts are packaged dependencies: Inter for ordinary text and Roboto Mono for
monospaced text. SVG contains glyph outlines; rendering requires no browser,
system font installation, or runtime font download. Unsupported characters raise
an explicit error; supply a FontProvider with suitable fallback fonts when needed.

## Develop and validate

```sh
python -m venv .venv
# Activate .venv for your shell, then:
python -m pip install -e '.[dev]' twine
python scripts/run_checks.py
python -m build --outdir build/dist
python scripts/check_distribution.py --dist build/dist
python scripts/build_site.py
```

`./run_checks.sh` is the equivalent POSIX entry point. Checks include rendering,
Python docstrings, standalone recipes, documentation coverage and local links.
Distribution checks install the wheel into a fresh environment and verify fonts,
symbols and image outputs. Generated files live under `build/`.

- [Release procedure](docs/guides/publishing.md)
- [Support and compatibility](docs/reference/support-policy.md)
- [Architecture](docs/architecture/charting-library.md)
- [Requirements](docs/requirements/README.md)

## License

[MIT](LICENSE). Copyright (c) 2026 Richard Lee.
Dependencies and font assets retain their respective licences.

See the [rendering capability inventory](docs/reference/rendering-capabilities.md) for every rendering family and its runnable gallery examples, including static desktops and mobile screen snapshots.

## External desktop and instrument packs

The 0.4.0 candidate includes `studio-digital` and `studio-analogue`, each with
the shared desktop/instrument appearance catalogue. Export a portable ZIP:

```sh
python -m unchartable.skin_pack studio-digital build/studio-digital.zip --browser-runtime build/browser-runtime
```

See [the host contract](docs/requirements/skin-host-contract.md),
[usage and migration gates](docs/guides/external-desktop-skins.md), and
[downloadable skins](https://rl337.org/unchartable/external-skins.html).
The new release must pass downstream wheel qualification before publication.

[Bubble Trouble](docs/guides/bubble-trouble.md) includes a reproducible bubble-biome desktop simulation with shared instrument controls.

Bundled and project-owned skins share one registry. See [skin discovery](docs/guides/skin-discovery.md). Run `python -m unchartable.skin_pack --list` to enumerate bundled IDs, or `--library build/skin-library` to export a browser-ready library with automatic discovery.

See [portable UI fonts and browser verification](docs/guides/portable-ui-fonts.md) for deterministic symbol coverage.

[Remaining skin replacement gates](docs/guides/skin-release-gates.md) track diagram, typography, syntax and browser visual acceptance.

[Consumer contract APIs and examples](docs/guides/consumer-skin-contract.md) cover semantic styles, exact edits, observation overflow, window intents, signed polar responses and PNG materials.

Compare the [skin identities and intentional palette families](docs/guides/skin-identities.md).

Built-in skin checks and coverage limits: [validation guide](docs/guides/builtin-skin-validation.md).
