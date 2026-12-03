Authored vector paths
=====================

Cubic and quadratic curves scaled inside a component viewport.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Figure, PathView, Path

>>> paths = (Path((('M',10,70),('C',30,0,65,0,85,70),('Q',120,120,150,35)),stroke='#4459b8',width=5),Path((('M',20,100),('L',60,100),('L',40,135),('Z',)),fill='#e76f51'))

>>> figure = Figure(PathView(paths,170,150),700,460)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/vector-paths.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: PathView

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
