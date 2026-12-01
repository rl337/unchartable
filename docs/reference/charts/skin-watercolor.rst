Watercolor
==========

The same observations, with a different visual skin. All observations are synthetic.

Install Python 3.11 or later, then install the current source checkout:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

For PNG, install the optional backend:

    python -m pip install "unchartable[pillow] @ git+https://github.com/rl337/unchartable.git"

Copy and run
------------

This example includes every import, creates its output directory, and writes
a self-contained SVG. No browser, external data or system fonts are needed.

>>> from pathlib import Path
>>> from unchartable import Chart, Series, ChartConfig, WidgetSkin, AquaSkin, Skin, render

>>> class ExampleSkin(WidgetSkin):
...     def chart_skin(self):
...         return Skin('#fcfbf8', '#46525a', '#e4e8e4', ('#aacdd4', '#dab8cd', '#c3d6b0', '#e7cbaa', '#c9c0e1', '#bfd8e5'))

>>> class ExampleConfig(ChartConfig):
...     def get_widget_skin(self):
...         return ExampleSkin(surface='#fcfbf8', ink='#46525a')

>>> chart = Chart(('Q1', 'Q2', 'Q3', 'Q4'), (Series('North', (12, 18, 15, 25)), Series('South', (8, 10, 19, 14))), title='Quarterly observations', y_label='Units')
>>> image = render(chart, config=ExampleConfig)
>>> Path('build/examples').mkdir(parents=True, exist_ok=True)
>>> _ = Path('build/examples/skin-watercolor.svg').write_bytes(image.data)
>>> image.media_type
'image/svg+xml'
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True
>>> Path('build/examples/skin-watercolor.svg').read_bytes() == image.data
True

API: WidgetSkin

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

    python -m doctest docs/reference/charts/skin-watercolor.rst

The full ./run_checks.sh command runs the chart recipes and Python docstrings.
