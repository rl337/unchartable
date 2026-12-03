Compact caption composition
===========================

A native service measures captions and fits the canvas height to its content.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import create_figure_composer, CompositionOptions, PieChart, FigureAnnotation

>>> model = PieChart(('A','B','C'),(5,3,2))

>>> options = CompositionOptions(width=1200,title='A compact comparison',subtitle='Synthetic observations',entries=(FigureAnnotation('All parts share a denominator of ten.'),))

>>> figure = create_figure_composer().layout(model,options)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/compact-composer.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: FigureComposer

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
