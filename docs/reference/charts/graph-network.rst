Deterministic network layout
============================

Bounded force ordering is packed into measured, nonoverlapping cells.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Figure, TypedDiagram, DiagramNode, DiagramEdge

>>> model = TypedDiagram(tuple(DiagramNode(str(i),f'Node {i}') for i in range(9)),tuple(DiagramEdge(str(i),str((i+1)%9)) for i in range(9)),layout='network',show_relation_labels=False)

>>> figure = Figure(model,1600,1200)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/graph-network.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: GraphOptions

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
