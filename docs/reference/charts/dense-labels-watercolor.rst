Dense labels / watercolor
=========================

Eleven wrapped, rotated labels with an explicitly highlighted observation.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import *

>>> class ExampleConfig(ChartConfig):
...     def get_widget_skin(self):
...         return palette_skin('watercolor')

>>> figure = Chart(tuple(f'Band {i} frequency' for i in range(11)),(Series('Energy',tuple(range(1,12)),colors=tuple('#e76f51' if i==5 else None for i in range(11)),color_labels=tuple('Selected' for _ in range(11))),),x_axis=Axis(label_wrap=75,label_angle=60),width=1200,height=700)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure, config=ExampleConfig)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/dense-labels-watercolor.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: Axis

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
