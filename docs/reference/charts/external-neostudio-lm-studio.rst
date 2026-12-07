neostudio-lm-studio
===================

Install:

    python -m pip install unchartable

Copy and run
------------

>>> from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette
>>> class Config(ChartConfig):
...     def get_skin_pack(self):
...         return load_skin_pack('neostudio-lm-studio')
...     def get_widget_skin(self):
...         return skin_pack_palette(self.get_skin_pack())
...
>>> content = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))
>>> figure = create_figure_service(Config).layout(Figure(content, 900, 320))
>>> from pathlib import Path
>>> from unchartable import render
>>> image = render(figure)
>>> Path('build/examples').mkdir(parents=True, exist_ok=True)
>>> _ = Path('build/examples/external-neostudio-lm-studio.svg').write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: SkinRegistry
