Gaussian Watercolor
===================

Synthetic data rendered with shared geometry in SVG or PNG.

Requires Python 3.11 or later:

    python -m pip install "unchartable[pillow]"

Copy and run
------------

>>> from pathlib import Path
>>> from unchartable import (CategoryShareRings, GaussianScatter, AnnotatedFigure, FigureAnnotation, PieChart, RingChart, Series, Figure, ChartConfig, PillowChartConfig, palette_skin, render)
>>> class ExampleConfig(ChartConfig):
...     def get_widget_skin(self):
...         return palette_skin('watercolor')
>>> chart = GaussianScatter((1,2,3,4,5),(2,4,3,5,4),groups=('A','B','A','B','A'),highlighted=('A',),sizes=(1,2,3,4,5))
>>> image = render(Figure(chart, 1000, 640), config=ExampleConfig)
>>> Path('build/examples').mkdir(parents=True, exist_ok=True)
>>> _ = Path('build/examples/gaussian-watercolor.svg').write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: GaussianScatter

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
