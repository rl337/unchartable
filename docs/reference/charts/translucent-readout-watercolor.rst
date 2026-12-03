Translucent Readout / watercolor
================================

Transparent inactive segments and translucent active segments.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import *

>>> class ExampleConfig(ChartConfig):
...     def get_widget_skin(self):
...         return palette_skin('watercolor')

>>> display = SevenSegmentDisplay('12.8',suffix='V',lit='#00aa8880',hide_inactive=True)

>>> service = create_figure_service(ExampleConfig)

>>> light = service.layout(Figure(display,300,140,padding=12,background='#ffffff'))

>>> dark = service.layout(Figure(display,300,140,padding=12,background='#111827'))

>>> figure = Scene(600,140,(Group(light.items),Group(dark.items,x=300)))

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure, config=ExampleConfig)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/translucent-readout-watercolor.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: SevenSegmentDisplay

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
