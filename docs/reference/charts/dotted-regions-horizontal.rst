Dotted regions / horizontal
===========================

Region arrangement is explicit; each heading and dotted stroke belongs to its side.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Figure, TypedDiagram, DiagramNode, DiagramRegion

>>> model = TypedDiagram((DiagramNode('a','First'),DiagramNode('b','Second')),regions=(DiagramRegion('one','First region',('a',)),DiagramRegion('two','Second region',('b',))),region_orientation='horizontal',boundary_style='paired-dotted')

>>> figure = Figure(model,1600,1000)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/dotted-regions-horizontal.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: DiagramRegion

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
