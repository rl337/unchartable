Groups within oriented regions
==============================

Flat groups remain inside their declared region; arrows cross region boundaries.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Figure, TypedDiagram, DiagramNode, DiagramEdge, DiagramGroup, DiagramRegion

>>> model = TypedDiagram(tuple(DiagramNode(x,x.upper(),kind='process') for x in ('a','b','c','d','e','f')),tuple(DiagramEdge(a,b,'flow') for a,b in (('a','b'),('b','c'),('c','d'),('d','e'),('e','f'))),kind='flow',groups=(DiagramGroup('g','Pair',('a','b')),),regions=(DiagramRegion('r1','Input',('a','b')),DiagramRegion('r2','Process',('c','d')),DiagramRegion('r3','Output',('e','f'))),region_orientation='vertical',show_relation_labels=False)

>>> figure = Figure(model,1800,2400)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/grouped-regions.svg").write_bytes(image.data)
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
