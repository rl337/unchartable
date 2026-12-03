Desktop: Neutral
================

Overlapping chart and terminal windows with a menu bar. Static appearance only.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Desktop, PlacedWindow, Window, TerminalView, ChartView, Chart, Series, Figure, ChartConfig, AquaSkin

>>> class ExampleConfig(ChartConfig):
...     def get_widget_skin(self):
...         return super().get_widget_skin()

>>> chart = Chart(('Jan','Feb','Mar'),(Series('Completed',(8,13,21)),),title='Project activity')

>>> desktop = Desktop((PlacedWindow(Window('Activity',ChartView(chart)),30,60,680,480), PlacedWindow(Window('Terminal',TerminalView(('$ render report','Reading synthetic observations...','Saved report.svg','Ready.'))),490,380,470,230)),menu_title='Workspace     File     View     Help')

>>> figure = Figure(desktop,1000,680,padding=0)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure, config=ExampleConfig)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/desktop-neutral.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: Desktop

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
