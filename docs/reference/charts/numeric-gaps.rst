Numeric samples and gaps
========================

Uneven numeric spacing and missing observations retain their meaning.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Chart, Series, Axis

>>> figure = Chart(('A','B','C','D','E'),(Series('Signal',(2,4,None,3,7)),),kind='line',x_values=(0,.5,2,5,8),x_axis=Axis(label='Time (s)'),title='Uneven samples with a missing interval',width=1000,height=640)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/numeric-gaps.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: Chart

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
