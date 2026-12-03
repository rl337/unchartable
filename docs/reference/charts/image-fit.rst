Embedded raster images
======================

The same self-contained PNG shown with contain, cover and stretch policies.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> import struct, zlib

>>> from unchartable import Figure, Row, Column, TextBlock, ImageView

>>> # A deterministic PNG generated with the standard library; no external assets.

>>> def chunk(kind, data):
...     return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)

>>> w,h = 80,40

>>> pixels = b''.join(b'\0'+b''.join(bytes((40+2*x,60+4*y,180)) for x in range(w)) for y in range(h))

>>> png = b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(pixels))+chunk(b'IEND',b'')

>>> figure = Figure(Row(tuple(Column((TextBlock(mode),ImageView(png,mode)),weights=(1,5)) for mode in ('contain','cover','stretch'))),900,360)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/image-fit.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: ImageView

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
