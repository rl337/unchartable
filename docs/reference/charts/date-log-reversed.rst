Dates and reversed logarithmic scale
====================================

UTC dates, explicit ticks and a reversed log axis share the native chart model.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from datetime import date

>>> from unchartable import Chart, Series, Axis, Scale

>>> x = (date(2026,1,1),date(2026,2,1),date(2026,4,1))

>>> figure = Chart(('Start','Middle','End'),(Series('Latency',(100,10,1)),),kind='line',x_values=x,x_axis=Axis(Scale('date'),format='%b %d'),y_axis=Axis(Scale('log',reverse=True),label='Latency (ms)'),title='Lower latency moves upwards',width=1000,height=640)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/date-log-reversed.svg").write_bytes(image.data)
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
