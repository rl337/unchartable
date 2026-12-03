Code Columns
============

Synthetic input rendered with portable shared geometry.

Requires Python 3.11 or later:

    python -m pip install "unchartable[pillow]"

Copy and run
------------

>>> from pathlib import Path
>>> from unchartable import (SevenSegmentDisplay, ScreenPointer, ScreenCaret, CodeFigure, TokenSpan, TypedDiagram, DiagramNode, DiagramEdge, DiagramGroup, DiagramRegion, Row, Figure, WidgetSkin, AquaSkin, palette_skin, ChartConfig, PillowChartConfig, render)
>>> class ExampleConfig(ChartConfig):
...     def get_widget_skin(self):
...         return WidgetSkin()
>>> chart = CodeFigure('first = 1\nsecond = 2\nthird = first + second\nprint(third)',columns=2,wrap=True,line_numbers=True,title='Consecutive columns',emphasis_lines=(3,),emphasis_ranges=((0,5),))
>>> image = render(Figure(chart, 800, 260, padding=24), config=ExampleConfig)
>>> Path('build/examples').mkdir(parents=True, exist_ok=True)
>>> _ = Path('build/examples/code-columns.svg').write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: CodeFigure

Parameters and errors
---------------------

Dimensions are scene units. Increase the viewport when measured labels or source
cannot fit; layout never silently discards content. Invalid roles, unsupported
characters and invalid geometry raise ValueError. See the linked API for limits.
For PNG, inherit ExampleConfig from PillowChartConfig and save image.data to
build/examples/code-columns.png. The configured renderer selects the output format.
