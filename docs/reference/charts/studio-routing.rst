Measured stereo recording
=========================

Two microphones, acoustic distances and electrical channel labels share measured routes.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import *

>>> output=GraphPort('out','out','signal')

>>> incoming=GraphPort('in','in','signal')

>>> model = DirectedGraph((
...     GraphNode('source','Instrument',(output,),symbol='violin'),
...     GraphNode('near','Near microphone',(incoming,output),symbol='recording-mic'),
...     GraphNode('far','Room microphone',(incoming,output),symbol='recording-mic'),
...     GraphNode('console','Stereo console',(GraphPort('left','in','L'),GraphPort('right','in','R'),output),symbol='processor-mixer'),
...     GraphNode('master','Master',(incoming,),symbol='output-speaker'),
...     ),(GraphEdge('source','out','near','in',style='acoustic',label='0.5 m'),GraphEdge('source','out','far','in',style='acoustic',label='3 m'),GraphEdge('near','out','console','left',label='L'),GraphEdge('far','out','console','right',label='R'),GraphEdge('console','out','master','in',label='stereo')),title='Two microphones and a stereo console')

>>> figure = Figure(model,1900,1450)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/studio-routing.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: GraphPlan

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
