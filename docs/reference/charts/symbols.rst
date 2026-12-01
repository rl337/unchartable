Symbol vocabulary
=================

Every built-in schematic symbol, drawn by the library. All observations are synthetic.

Install Python 3.11 or later, then install the current source checkout:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

For PNG, install the optional backend:

    python -m pip install "unchartable[pillow] @ git+https://github.com/rl337/unchartable.git"

Copy and run
------------

This example includes every import, creates its output directory, and writes
a self-contained SVG. No browser, external data or system fonts are needed.

>>> from pathlib import Path
>>> from unchartable import SchematicSymbols, DirectedGraph, GraphNode, Figure, render

>>> names = SchematicSymbols().ids[:12]

>>> chart = Figure(DirectedGraph(tuple(GraphNode(str(i), name, symbol=name, position=(24+(i % 4)*360, 64+(i // 4)*200)) for i, name in enumerate(names)), (), title='Symbol selection'), 1800, 1600)
>>> image = render(chart)
>>> Path('build/examples').mkdir(parents=True, exist_ok=True)
>>> _ = Path('build/examples/symbols.svg').write_bytes(image.data)
>>> image.media_type
'image/svg+xml'
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True
>>> Path('build/examples/symbols.svg').read_bytes() == image.data
True

API: SchematicSymbols

Sizing and formats
------------------

render(chart) returns bytes and a media type; it does not write files.
Cartesian Chart objects use their width/height. Other components use a
1280-by-800 Figure by default. For explicit sizing, wrap a component in
Figure(component, width=1000, height=800). Wrap a Cartesian Chart in
ChartView(chart) before placing it inside a Figure.

To export PNG, pass config=PillowChartConfig to render and save image.data
with a .png suffix. For a custom Config, subclass PillowChartConfig instead
of ChartConfig. Changing only the filename does not change the image format.

Common errors
-------------

Use matching label/value lengths and finite numbers. None is supported for
missing Cartesian observations and heatmap cells, but not radial values.
A ValueError about viewport size or overlapping labels means the allocated
content area is too small: enlarge the Figure or shorten labels. Panel charts
need at least 320 units of height per child chart after padding and gaps.

Run the documentation checks
----------------------------

From a development checkout with the dev extra installed:

    python -m doctest docs/reference/charts/symbols.rst

The full ./run_checks.sh command runs the chart recipes and Python docstrings.
