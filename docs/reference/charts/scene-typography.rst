Typography, clipping and transparency
=====================================

Bold, italic and mono glyph outlines; overlapping translucent groups share SVG and PNG geometry.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Scene, Rectangle, Group, Circle, Text

>>> figure = Scene(900,400,(Rectangle(0,0,900,400,'#f3f5fa'),Text(35,30,'Normal / bold / italic','#253048',size=28),Text(35,85,'Bold report heading','#253048',size=28,weight=700),Text(35,140,'Italic annotation','#253048',size=24,style='italic'),Text(35,200,'monospace: 0123456789','#253048',size=22,family='monospace'),Group((Circle(690,170,100,'#4459b8'),Circle(760,210,100,'#e76f51')),clip=(570,60,280,250),opacity=.65),Text(35,320,'Text becomes portable vector outlines.','#253048',size=20)))

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/scene-typography.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: Scene

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
