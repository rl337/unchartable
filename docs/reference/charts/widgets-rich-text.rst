Measured widgets and rich text
==============================

Styled spans, wrapped captions and buttons arranged at measured heights.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Figure, Window, MeasuredColumn, RichText, Span, TextBlock, Sized, Row, Button

>>> content = MeasuredColumn((RichText((Span('A measured report\n',size=28),Span('Signal ',color='#4459b8',size=20),Span('ready',family='monospace',size=20))),TextBlock('Each paragraph keeps its readable size. Buttons below are static visual components, with no event handling.'),Sized(Row((Button('Export SVG'),Button('Export PNG'))),56)))

>>> figure = Figure(Window('Report controls',content),800,380)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/widgets-rich-text.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: MeasuredColumn

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
