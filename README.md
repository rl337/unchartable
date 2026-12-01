# Unchartable

A Python charting library with shared layout and interchangeable SVG and Pillow
renderers, composed with **pyiv**.

The first implementation supports grouped, stacked, and percentage-share bars;
line, area, and scatter charts; numeric X coordinates; titles, axis labels,
legends, and custom skins. SVG requires only pyiv; PNG uses the Pillow extra.
This is an early development version, not yet published on PyPI.

## Install from this checkout

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
./run_checks.sh
```

For SVG-only use, install `-e .`; for PNG, install `-e '.[pillow]'`.

## Use

```python
from pathlib import Path
from unchartable import Chart, Series, create_chart_service, PillowChartConfig

chart = Chart(
    categories=('Q1', 'Q2', 'Q3'),
    series=(Series('Revenue', (12, 18, 15)), Series('Costs', (8, 10, 9))),
    title='Quarterly comparison', y_label='USD thousands',
)
Path('comparison.svg').write_bytes(create_chart_service().render(chart).data)
Path('comparison.png').write_bytes(
    create_chart_service(PillowChartConfig).render(chart).data
)
```

For a generated gallery: `python examples/render_gallery.py` writes into `build/`.
Build distributions with `python -m build --outdir build/dist`.

- [Architecture and extension hooks](docs/architecture/charting-library.md)
- [Socials migration status and limitations](docs/architecture/socials-migration.md)
- [Requirements](docs/requirements/README.md)
- [Agent guide](AGENTS.md)

The original `chart.py` and `svg.py` remain historical reference only. They are
excluded from the installed package; their API is not a compatibility contract.
