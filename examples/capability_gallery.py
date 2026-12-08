"""Self-contained native recipes shared by the gallery and executable docs."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Recipe:
    slug: str
    family: str
    title: str
    description: str
    api: str
    source: str


RECIPES = []

def add(slug, family, title, description, api, source):
    RECIPES.append(Recipe(slug, family, title, description, api, source.strip()))


for name in ('neutral','aqua'):
    add('desktop-'+name,'screens','Desktop: '+name.title(),
        'Overlapping chart and terminal windows with a menu bar. Static appearance only.', 'Desktop', '''
from unchartable import Desktop, PlacedWindow, Window, TerminalView, ChartView, Chart, Series, Figure, ChartConfig, AquaSkin
class ExampleConfig(ChartConfig):
    def get_widget_skin(self):
        return SKIN
chart = Chart(('Jan','Feb','Mar'),(Series('Completed',(8,13,21)),),title='Project activity')
desktop = Desktop((PlacedWindow(Window('Activity',ChartView(chart)),30,60,680,480), PlacedWindow(Window('Terminal',TerminalView(('$ render report','Reading synthetic observations...','Saved report.svg','Ready.'))),490,380,470,230)),menu_title='Workspace     File     View     Help')
figure = Figure(desktop,1000,680,padding=0)
'''.replace('return SKIN', 'return AquaSkin()' if name=='aqua' else 'return super().get_widget_skin()'))

add('terminal-scroll','screens','Terminal viewport','Long output clips inside a scrolled, monospaced window.','TerminalView','''
from unchartable import Figure, Window, TerminalView
lines = tuple(f'[{i:02d}] completed synthetic observation batch' for i in range(18))
figure = Figure(Window('Scrolled output',TerminalView(lines,font_size=20,scroll_line=8)),800,340)
''')

add('widgets-rich-text','composition','Measured widgets and rich text','Styled spans, wrapped captions and buttons arranged at measured heights.','MeasuredColumn','''
from unchartable import Figure, Window, MeasuredColumn, RichText, Span, TextBlock, Sized, Row, Button
content = MeasuredColumn((RichText((Span('A measured report\\n',size=28),Span('Signal ',color='#4459b8',size=20),Span('ready',family='monospace',size=20))),TextBlock('Each paragraph keeps its readable size. Buttons below are static visual components, with no event handling.'),Sized(Row((Button('Export SVG'),Button('Export PNG'))),56)))
figure = Figure(Window('Report controls',content),800,380)
''')

add('skin-pack-chrome','skins','SVG skin pack chrome','Window and button chrome from a packaged SVG Skin Pack (desktop-instruments-v1).','SkinPack','''
from unchartable import Figure, Window, Button, TextBlock, Column, Row, Sized
from unchartable.skin_pack.builtin import load_packaged_skin_pack
pack = load_packaged_skin_pack('neutral')
assert pack.manifest.profile == 'desktop-instruments-v1'
content = Column((TextBlock('Pack id: '+pack.manifest.id), Sized(Row((Button('Export'), Button('Share'))), 48)))
figure = Figure(Window('Skin pack chrome', content), 720, 320)
''')

add('vector-paths','composition','Authored vector paths','Cubic and quadratic curves scaled inside a component viewport.','PathView','''
from unchartable import Figure, PathView, Path
paths = (Path((('M',10,70),('C',30,0,65,0,85,70),('Q',120,120,150,35)),stroke='#4459b8',width=5),Path((('M',20,100),('L',60,100),('L',40,135),('Z',)),fill='#e76f51'))
figure = Figure(PathView(paths,170,150),700,460)
''')

add('image-fit','composition','Embedded raster images','The same self-contained PNG shown with contain, cover and stretch policies.','ImageView','''
import struct, zlib
from unchartable import Figure, Row, Column, TextBlock, ImageView
# A deterministic PNG generated with the standard library; no external assets.
def chunk(kind, data):
    return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
w,h = 80,40
pixels = b''.join(b'\\0'+b''.join(bytes((40+2*x,60+4*y,180)) for x in range(w)) for y in range(h))
png = b'\\x89PNG\\r\\n\\x1a\\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(pixels))+chunk(b'IEND',b'')
figure = Figure(Row(tuple(Column((TextBlock(mode),ImageView(png,mode)),weights=(1,5)) for mode in ('contain','cover','stretch'))),900,360)
''')

add('scientific-explicit-panels','scientific','Explicit bins and missing data','Aligned lines, supplied percentage shares and a heatmap preserve irregular bins and shared markers.','ScientificPanels','''
from unchartable import ScientificPanels, ScientificPanel, PanelSeries, PanelScale, PanelMarker, Figure, AnnotatedFigure
panels = (
    ScientificPanel('signal','Measured signal','V','Voltage',(PanelSeries('signal','Signal',(2,None,8,4)),PanelSeries('reference','Reference',(3,None,6,5),dashed=True)),domain=(0,10)),
    ScientificPanel('shares','Composition','%','Share',(PanelSeries('low','Low',(30,None,60,40)),PanelSeries('high','High',(70,None,40,60))),kind='shares',domain=(0,100)),
    ScientificPanel('heat','Band energy','dB','Band',(PanelSeries('low','Low',(-8,None,4,2)),PanelSeries('high','High',(-3,None,8,5))),kind='heatmap',scale='energy'))
model = ScientificPanels((0,1,2,4,6),(.2,1.7,2.5,5.5),panels,'Time (s)','Grey indicates missing observations.',scales=(PanelScale('energy',(-10,10),'dB',('#4459b8','#ffffff','#e76f51'),'diverging'),),markers=(PanelMarker(2.5,'Event'),))
figure = Figure(AnnotatedFigure(model,title='Aligned measurements'),1600,1300,padding=0)
''')

add('compact-composer','composition','Compact caption composition','A native service measures captions and fits the canvas height to its content.','FigureComposer','''
from unchartable import create_figure_composer, CompositionOptions, PieChart, FigureAnnotation
model = PieChart(('A','B','C'),(5,3,2))
options = CompositionOptions(width=1200,title='A compact comparison',subtitle='Synthetic observations',entries=(FigureAnnotation('All parts share a denominator of ten.'),))
figure = create_figure_composer().layout(model,options)
''')

add('numeric-gaps','cartesian','Numeric samples and gaps','Uneven numeric spacing and missing observations retain their meaning.','Chart','''
from unchartable import Chart, Series, Axis
figure = Chart(('A','B','C','D','E'),(Series('Signal',(2,4,None,3,7)),),kind='line',x_values=(0,.5,2,5,8),x_axis=Axis(label='Time (s)'),title='Uneven samples with a missing interval',width=1000,height=640)
''')
add('date-log-reversed','cartesian','Dates and reversed logarithmic scale','UTC dates, explicit ticks and a reversed log axis share the native chart model.','Axis','''
from datetime import date
from unchartable import Chart, Series, Axis, Scale
x = (date(2026,1,1),date(2026,2,1),date(2026,4,1))
figure = Chart(('Start','Middle','End'),(Series('Latency',(100,10,1)),),kind='line',x_values=x,x_axis=Axis(Scale('date'),format='%b %d'),y_axis=Axis(Scale('log',reverse=True),label='Latency (ms)'),title='Lower latency moves upwards',width=1000,height=640)
''')

add('scene-typography','composition','Typography, clipping and transparency','Bold, italic and mono glyph outlines; overlapping translucent groups share SVG and PNG geometry.','Scene','''
from unchartable import Scene, Rectangle, Group, Circle, Text
figure = Scene(900,400,(Rectangle(0,0,900,400,'#f3f5fa'),Text(35,30,'Normal / bold / italic','#253048',size=28),Text(35,85,'Bold report heading','#253048',size=28,weight=700),Text(35,140,'Italic annotation','#253048',size=24,style='italic'),Text(35,200,'monospace: 0123456789','#253048',size=22,family='monospace'),Group((Circle(690,170,100,'#4459b8'),Circle(760,210,100,'#e76f51')),clip=(570,60,280,250),opacity=.65),Text(35,320,'Text becomes portable vector outlines.','#253048',size=20)))
''')

add('resolved-mobile-snapshots','screens','Resolved mobile screen snapshots','An authored mobile-style screen shown before and after a supplied state change. No mobile OS or event engine is simulated.','ResolvedSceneService','''
from unchartable import create_render_session, Scene, Group, Rectangle, Text
nodes = [dict(id='surface',type='rect',width=360,height=560,fill='#edf0f7',radius=24),dict(id='clock',type='text',x=24,y=34,text='9:41',font='ui',font_size=16,color='#253048'),dict(id='heading',type='text',x=24,y=90,text='Messages',font='ui',font_size=28,color='#253048'),dict(id='card',type='rect',x=20,y=130,width=320,height=110,fill='#ffffff',radius=14),dict(id='message',type='text',x=40,y=175,text='Report ready to review.',font='ui',font_size=18,color='#253048'),dict(id='status',type='text',x=40,y=210,text='Unread',font='ui',font_size=14,color='#4459b8'),dict(id='reply',type='rect',x=20,y=430,width=320,height=64,fill='#ffffff',radius=12),dict(id='reply-text',type='text',x=38,y=468,text='Type a reply',font='ui',font_size=18,color='#68717a'),dict(id='caret',type='caret',x=175,y=445,height=24,visible=False)]
document = dict(canvas=dict(width=360,height=560),nodes=nodes)
session = create_render_session()
before = session.snapshots.layout(document)
after = session.snapshots.layout(document,state={'status':{'text':'Read'},'reply-text':{'text':'Looks good'},'caret':{'visible':True}})
figure = Scene(820,650,(Rectangle(0,0,820,650,'#ffffff'),Text(30,20,'Base screen','#253048',size=20),Text(430,20,'Supplied snapshot','#253048',size=20),Group(before.items,30,65),Group(after.items,430,65)))
''')


def capability_examples(Example):
    from unchartable import ChartConfig
    for recipe in RECIPES:
        scope = {}
        exec(compile(recipe.source,recipe.slug,'exec'),scope)
        config = scope.get('ExampleConfig',ChartConfig)
        yield Example(recipe.slug,recipe.family,recipe.title,recipe.description,scope['figure'],config().get_widget_skin())

add('decorative-nodes','diagrams','Decorative node bodies','Spherical and rounded-box bodies retain measured ports and routed connections.','BombNodeShape',"""
from unchartable import Figure, DirectedGraph, GraphNode, GraphPort, GraphEdge, BombNodeShape
nodes = (GraphNode('a','Source',(GraphPort('out','out','signal'),),shape=BombNodeShape()),GraphNode('b','Output',(GraphPort('in','in','signal'),),shape=BombNodeShape(rounded_rectangle=True)))
figure = Figure(DirectedGraph(nodes,(GraphEdge('a','out','b','in'),)),1000,420)
""")
add('data-callouts','cartesian','Data-anchored callouts','Annotations retain data coordinates when charts are resized.','Annotation',"""
from unchartable import Chart, Series, Annotation
figure = Chart(('Jan','Feb','Mar'),(Series('Orders',(12,24,18)),),kind='line',title='Peak activity',annotations=(Annotation(1,24,'Peak'),),width=1000,height=640)
""")
add('numeric-readouts','composition','Signed decimal readouts','Seven-segment numerals show negative values, decimals and a unit suffix.','SevenSegmentDisplay',"""
from unchartable import Figure, Row, SevenSegmentDisplay
figure = Figure(Row((SevenSegmentDisplay('-12.5',suffix='dB',digit_height=90),SevenSegmentDisplay('98.6',suffix='F',digit_height=90))),1100,240)
""")

add('external-studio-digital', 'skins', 'studio-digital external artwork', 'A distributable pack supplies desktop parts and controlled instruments.', 'NumericWidget', "from unchartable import Figure, Row, SkinSymbol, SkinPanel, SkinControl, NumericWidget, NumericValue, ChartConfig, create_figure_service\nfrom unchartable.skin_pack import load_packaged_skin_pack\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_packaged_skin_pack('studio-digital')\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB', '-3.250'), 'knob', 'Gain'), 'Input'), SkinPanel(SkinControl('power', 'boolean', True, 'Enabled'), 'Settings'), SkinSymbol('chrome', 'launcher')))\nfigure = create_figure_service(Config).layout(Figure(content, 1000, 360))")

add('external-studio-analogue', 'skins', 'studio-analogue external artwork', 'A distributable pack supplies desktop parts and controlled instruments.', 'NumericWidget', "from unchartable import Figure, Row, SkinSymbol, SkinPanel, SkinControl, NumericWidget, NumericValue, ChartConfig, create_figure_service\nfrom unchartable.skin_pack import load_packaged_skin_pack\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_packaged_skin_pack('studio-analogue')\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB', '-3.250'), 'knob', 'Gain'), 'Input'), SkinPanel(SkinControl('power', 'boolean', True, 'Enabled'), 'Settings'), SkinSymbol('chrome', 'launcher')))\nfigure = create_figure_service(Config).layout(Figure(content, 1000, 360))")

add('external-benthic', 'skins', 'benthic', 'Bundled external artwork selected by ID.', 'SkinRegistry', "from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_skin_pack('benthic')\n    def get_widget_skin(self):\n        return skin_pack_palette(self.get_skin_pack())\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))\nfigure = create_figure_service(Config).layout(Figure(content, 900, 320))")

add('external-skittles', 'skins', 'skittles', 'Bundled external artwork selected by ID.', 'SkinRegistry', "from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_skin_pack('skittles')\n    def get_widget_skin(self):\n        return skin_pack_palette(self.get_skin_pack())\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))\nfigure = create_figure_service(Config).layout(Figure(content, 900, 320))")

add('external-watercolor', 'skins', 'watercolor', 'Bundled external artwork selected by ID.', 'SkinRegistry', "from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_skin_pack('watercolor')\n    def get_widget_skin(self):\n        return skin_pack_palette(self.get_skin_pack())\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))\nfigure = create_figure_service(Config).layout(Figure(content, 900, 320))")

add('external-dusk', 'skins', 'dusk', 'Bundled external artwork selected by ID.', 'SkinRegistry', "from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_skin_pack('dusk')\n    def get_widget_skin(self):\n        return skin_pack_palette(self.get_skin_pack())\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))\nfigure = create_figure_service(Config).layout(Figure(content, 900, 320))")

add('external-neostudio-macos', 'skins', 'neostudio-macos', 'Bundled external artwork selected by ID.', 'SkinRegistry', "from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_skin_pack('neostudio-macos')\n    def get_widget_skin(self):\n        return skin_pack_palette(self.get_skin_pack())\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))\nfigure = create_figure_service(Config).layout(Figure(content, 900, 320))")

add('external-neostudio-linux', 'skins', 'neostudio-linux', 'Bundled external artwork selected by ID.', 'SkinRegistry', "from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_skin_pack('neostudio-linux')\n    def get_widget_skin(self):\n        return skin_pack_palette(self.get_skin_pack())\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))\nfigure = create_figure_service(Config).layout(Figure(content, 900, 320))")

add('external-neostudio-vscode', 'skins', 'neostudio-vscode', 'Bundled external artwork selected by ID.', 'SkinRegistry', "from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_skin_pack('neostudio-vscode')\n    def get_widget_skin(self):\n        return skin_pack_palette(self.get_skin_pack())\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))\nfigure = create_figure_service(Config).layout(Figure(content, 900, 320))")

add('external-neostudio-lm-studio', 'skins', 'neostudio-lm-studio', 'Bundled external artwork selected by ID.', 'SkinRegistry', "from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_skin_pack('neostudio-lm-studio')\n    def get_widget_skin(self):\n        return skin_pack_palette(self.get_skin_pack())\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))\nfigure = create_figure_service(Config).layout(Figure(content, 900, 320))")

add('external-bubble-trouble', 'skins', 'bubble-trouble', 'Bundled external artwork selected by ID.', 'SkinRegistry', "from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_skin_pack('bubble-trouble')\n    def get_widget_skin(self):\n        return skin_pack_palette(self.get_skin_pack())\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))\nfigure = create_figure_service(Config).layout(Figure(content, 900, 320))")

add('external-neutral', 'skins', 'neutral', 'Bundled external artwork selected by ID.', 'SkinRegistry', "from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_skin_pack('neutral')\n    def get_widget_skin(self):\n        return skin_pack_palette(self.get_skin_pack())\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))\nfigure = create_figure_service(Config).layout(Figure(content, 900, 320))")

add('external-aqua', 'skins', 'aqua', 'Bundled external artwork selected by ID.', 'SkinRegistry', "from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_skin_pack('aqua')\n    def get_widget_skin(self):\n        return skin_pack_palette(self.get_skin_pack())\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))\nfigure = create_figure_service(Config).layout(Figure(content, 900, 320))")

add('external-flowchart-basic', 'skins', 'flowchart-basic', 'Bundled external artwork selected by ID.', 'SkinRegistry', "from unchartable import Figure, Row, SkinPanel, NumericWidget, NumericValue, ChartConfig, create_figure_service, load_skin_pack, skin_pack_palette\nclass Config(ChartConfig):\n    def get_skin_pack(self):\n        return load_skin_pack('flowchart-basic')\n    def get_widget_skin(self):\n        return skin_pack_palette(self.get_skin_pack())\ncontent = Row((SkinPanel(NumericWidget('gain', NumericValue(-3.25, -60, 0, .25, 'dB'), 'knob', 'Gain'), 'Input'), SkinPanel(NumericWidget('level', NumericValue(-12, -60, 0, .1, 'dBFS'), 'meter', 'Level'), 'Output')))\nfigure = create_figure_service(Config).layout(Figure(content, 900, 320))")
