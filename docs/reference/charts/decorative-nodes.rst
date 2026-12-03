Decorative node bodies
======================

Spherical and rounded-box bodies retain measured ports and routed connections.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Figure, DirectedGraph, GraphNode, GraphPort, GraphEdge, BombNodeShape

>>> nodes = (GraphNode('a','Source',(GraphPort('out','out','signal'),),shape=BombNodeShape()),GraphNode('b','Output',(GraphPort('in','in','signal'),),shape=BombNodeShape(rounded_rectangle=True)))

>>> figure = Figure(DirectedGraph(nodes,(GraphEdge('a','out','b','in'),)),1000,420)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/decorative-nodes.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: BombNodeShape

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
