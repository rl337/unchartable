Automatic feedback loop
=======================

Cyclic connectivity is laid out without reversing the supplied edges.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Figure, TypedDiagram, DiagramNode, DiagramEdge

>>> model = TypedDiagram(tuple(DiagramNode(x,x.upper()) for x in ('a','b','c')),(DiagramEdge('a','b'),DiagramEdge('b','c'),DiagramEdge('c','a')),show_relation_labels=False)

>>> figure = Figure(model,1000,1000)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/graph-feedback.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: TypedDiagram

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
