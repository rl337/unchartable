SVG skin pack chrome
====================

Window and button chrome from a packaged SVG Skin Pack (desktop-instruments-v1).

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import Figure, Window, Button, TextBlock, Column, Row, Sized
>>> from unchartable.skin_pack.builtin import load_packaged_skin_pack

>>> pack = load_packaged_skin_pack('neutral')

>>> assert pack.manifest.profile == 'desktop-instruments-v1'

>>> content = Column((TextBlock('Pack id: '+pack.manifest.id), Sized(Row((Button('Export'), Button('Share'))), 48)))

>>> figure = Figure(Window('Skin pack chrome', content), 720, 320)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/skin-pack-chrome.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: SkinPack

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
