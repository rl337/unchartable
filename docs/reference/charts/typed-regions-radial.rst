Typed Regions Radial
====================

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
>>> chart = TypedDiagram((DiagramNode('a','First','process'),DiagramNode('b','Second','input')),(DiagramEdge('a','b','flow'),),kind='flow',regions=(DiagramRegion('left','Inside',('a',)),DiagramRegion('right','Outside',('b',),label_angle=15)),region_layout='radial',title='Boundaries')
>>> image = render(Figure(chart, 1400, 1000, padding=24), config=ExampleConfig)
>>> Path('build/examples').mkdir(parents=True, exist_ok=True)
>>> _ = Path('build/examples/typed-regions-radial.svg').write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: TypedDiagram

Parameters and errors
---------------------

Dimensions are scene units. Increase the viewport when measured labels or source
cannot fit; layout never silently discards content. Invalid roles, unsupported
characters and invalid geometry raise ValueError. See the linked API for limits.
For PNG, inherit ExampleConfig from PillowChartConfig and save image.data to
build/examples/typed-regions-radial.png. The configured renderer selects the output format.
