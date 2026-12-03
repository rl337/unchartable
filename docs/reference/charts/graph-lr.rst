Direction LR
============

Measured cards and original directed edges follow the selected orientation.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Figure, TypedDiagram, DiagramNode, DiagramEdge

>>> model = TypedDiagram((DiagramNode('a','Input'),DiagramNode('b','Process'),DiagramNode('c','Output')),(DiagramEdge('a','b'),DiagramEdge('b','c')),direction='LR')

>>> figure = Figure(model,1200,1100)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/graph-lr.svg").write_bytes(image.data)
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
