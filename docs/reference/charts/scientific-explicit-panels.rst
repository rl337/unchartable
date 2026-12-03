Explicit bins and missing data
==============================

Aligned lines, supplied percentage shares and a heatmap preserve irregular bins and shared markers.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import ScientificPanels, ScientificPanel, PanelSeries, PanelScale, PanelMarker, Figure, AnnotatedFigure

>>> panels = (
...     ScientificPanel('signal','Measured signal','V','Voltage',(PanelSeries('signal','Signal',(2,None,8,4)),PanelSeries('reference','Reference',(3,None,6,5),dashed=True)),domain=(0,10)),
...     ScientificPanel('shares','Composition','%','Share',(PanelSeries('low','Low',(30,None,60,40)),PanelSeries('high','High',(70,None,40,60))),kind='shares',domain=(0,100)),
...     ScientificPanel('heat','Band energy','dB','Band',(PanelSeries('low','Low',(-8,None,4,2)),PanelSeries('high','High',(-3,None,8,5))),kind='heatmap',scale='energy'))

>>> model = ScientificPanels((0,1,2,4,6),(.2,1.7,2.5,5.5),panels,'Time (s)','Grey indicates missing observations.',scales=(PanelScale('energy',(-10,10),'dB',('#4459b8','#ffffff','#e76f51'),'diverging'),),markers=(PanelMarker(2.5,'Event'),))

>>> figure = Figure(AnnotatedFigure(model,title='Aligned measurements'),1600,1300,padding=0)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/scientific-explicit-panels.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: ScientificPanels

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
