studio-analogue external artwork
========================================

Install:

    python -m pip install unchartable

Copy and run
------------

>>> from unchartable import Figure, Row, SkinSymbol, SkinPanel, SkinControl, NumericWidget, NumericValue, ChartConfig, create_figure_service
>>> from unchartable.skin_pack import load_packaged_skin_pack
>>> class Config(ChartConfig):
...     def get_skin_pack(self):
...         return load_packaged_skin_pack('studio-analogue')
...
>>> content = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB', '-3.250'), 'knob', 'Gain'), 'Input'), SkinPanel(SkinControl('power', 'boolean', True, 'Enabled'), 'Settings'), SkinSymbol('chrome', 'launcher')))
>>> figure = create_figure_service(Config).layout(Figure(content, 1000, 360))
>>> from pathlib import Path
>>> from unchartable import render
>>> image = render(figure)
>>> Path('build/examples').mkdir(parents=True, exist_ok=True)
>>> _ = Path('build/examples/external-studio-analogue.svg').write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: NumericWidget
