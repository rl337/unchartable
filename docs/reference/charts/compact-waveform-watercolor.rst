Compact Waveform / watercolor
=============================

Explicit min/max bins, including an absent interval.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import *

>>> class ExampleConfig(ChartConfig):
...     def get_widget_skin(self):
...         return palette_skin('watercolor')

>>> figure = Figure(CompactWaveform((0,1,2,4,5),(-.8,-.3,None,-.6),(.4,.9,None,.7),axes=True),600,140,padding=0)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure, config=ExampleConfig)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/compact-waveform-watercolor.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: CompactWaveform

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
