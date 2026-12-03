Rings Zero Cutout
=================

Synthetic data rendered with shared geometry in SVG or PNG.

Requires Python 3.11 or later:

    python -m pip install "unchartable[pillow]"

Copy and run
------------

>>> from pathlib import Path
>>> from unchartable import (CategoryShareRings, GaussianScatter, AnnotatedFigure, FigureAnnotation, PieChart, RingChart, Series, Figure, ChartConfig, PillowChartConfig, palette_skin, render)
>>> ExampleConfig = ChartConfig
>>> chart = RingChart(('A','B'),(Series('Now',(2,3)),Series('Before',(3,2))),hole=0)
>>> image = render(Figure(chart, 1000, 640), config=ExampleConfig)
>>> Path('build/examples').mkdir(parents=True, exist_ok=True)
>>> _ = Path('build/examples/rings-zero-cutout.svg').write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: RingChart

Parameters and limits
---------------------

Use matching finite observations and explicit labels. Category rings share a
positive denominator; dataset rings normalise each dataset independently. Density
bandwidth is .02–.18 of each displayed axis and is peak-normalised to one. The
standard grid is 160 by 120. Highlighting never changes density or size encoding.
Annotation text is measured before drawing; overflow raises ValueError. Enlarge
the figure or shorten captions rather than shrinking exported text.

For PNG, derive ExampleConfig from PillowChartConfig and save image.data to a
.png file. The returned media type follows the configured renderer, not filename.
