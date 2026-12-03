Horizontal text fitting
=======================

Fitting preserves glyph height and applies start, middle and end anchors.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Scene, Text, Rectangle

>>> figure = Scene(600,220,(Rectangle(0,0,600,220,'#ffffff'),Text(30,30,'A long heading fitted to its slot','#223344',28,max_width=180),Text(300,90,'Centred heading','#223344',28,'middle',max_width=160),Text(570,150,'Right aligned heading','#223344',28,'end',max_width=140)))

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/fitted-text.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: Text

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
