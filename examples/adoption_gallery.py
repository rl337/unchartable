"""Runnable examples of fitting, compact observations and graph policies."""
from capability_gallery import add

for skin in ('neutral','aqua','benthic','skittles','watercolor','dusk'):
    setup = '''
from unchartable import *
class ExampleConfig(ChartConfig):
    def get_widget_skin(self):
        return SKIN
'''.replace('SKIN', 'WidgetSkin()' if skin=='neutral' else 'AquaSkin()' if skin=='aqua' else f"palette_skin('{skin}')")
    recipes=(
      ('compact-waveform','CompactWaveform','Explicit min/max bins, including an absent interval.',"CompactWaveform((0,1,2,4,5),(-.8,-.3,None,-.6),(.4,.9,None,.7),axes=True)"),
      ('compact-spectrum','CompactSpectrum','Supplied frequency positions and magnitudes without resampling.',"CompactSpectrum((20,100,400,1000,4000),(1,3,None,2,1),(20,4000),(0,4),axes=True)"),
      ('compact-meter','CompactMeter','Segmented stereo levels with supplied peak values.',"CompactMeter((-18,-9),peaks=(-6,-3),axes=True)"),
      ('translucent-readout','SevenSegmentDisplay','Transparent inactive segments and translucent active segments.',"SevenSegmentDisplay('12.8',suffix='V',lit='#00aa8880',hide_inactive=True)"),
    )
    for slug,api,description,expression in recipes:
        source=setup+f'figure = Figure({expression},600,140,padding=0)\n'
        if slug=='translucent-readout':
            source=setup+f'display = {expression}\n'+'''service = create_figure_service(ExampleConfig)
light = service.layout(Figure(display,300,140,padding=12,background='#ffffff'))
dark = service.layout(Figure(display,300,140,padding=12,background='#111827'))
figure = Scene(600,140,(Group(light.items),Group(dark.items,x=300)))
'''
        add(slug+'-'+skin,'scientific',slug.replace('-',' ').title()+' / '+skin,description,api,source)
    add('signed-scale-'+skin,'scientific','Signed scale / '+skin,'A neutral midpoint and symmetric-log colour transform preserve missing data.','ColorScale',setup+"figure = Heatmap(('A','B','C','D','E'),('Near','Far'),((-100,-1,0,1,100),(-10,None,0,.1,10)),colors=ColorScale(domain=(-100,100),midpoint=0,transform='symlog',linear_threshold=1))")
    add('dense-labels-'+skin,'cartesian','Dense labels / '+skin,'Eleven wrapped, rotated labels with an explicitly highlighted observation.','Axis',setup+"figure = Chart(tuple(f'Band {i} frequency' for i in range(11)),(Series('Energy',tuple(range(1,12)),colors=tuple('#e76f51' if i==5 else None for i in range(11)),color_labels=tuple('Selected' for _ in range(11))),),x_axis=Axis(label_wrap=75,label_angle=60),width=1200,height=700)")

add('fitted-text','composition','Horizontal text fitting','Fitting preserves glyph height and applies start, middle and end anchors.','Text','''
from unchartable import Scene, Text, Rectangle
figure = Scene(600,220,(Rectangle(0,0,600,220,'#ffffff'),Text(30,30,'A long heading fitted to its slot','#223344',28,max_width=180),Text(300,90,'Centred heading','#223344',28,'middle',max_width=160),Text(570,150,'Right aligned heading','#223344',28,'end',max_width=140)))
''')
for direction in ('LR','RL','TB','BT'):
    add('graph-'+direction.lower(),'diagrams','Direction '+direction,'Measured cards and original directed edges follow the selected orientation.','TypedDiagram',f'''
from unchartable import Figure, TypedDiagram, DiagramNode, DiagramEdge
model = TypedDiagram((DiagramNode('a','Input'),DiagramNode('b','Process'),DiagramNode('c','Output')),(DiagramEdge('a','b'),DiagramEdge('b','c')),direction='{direction}')
figure = Figure(model,1200,1100)
''')
add('graph-feedback','diagrams','Automatic feedback loop','Cyclic connectivity is laid out without reversing the supplied edges.','TypedDiagram','''
from unchartable import Figure, TypedDiagram, DiagramNode, DiagramEdge
model = TypedDiagram(tuple(DiagramNode(x,x.upper()) for x in ('a','b','c')),(DiagramEdge('a','b'),DiagramEdge('b','c'),DiagramEdge('c','a')),show_relation_labels=False)
figure = Figure(model,1000,1000)
''')
add('graph-network','diagrams','Deterministic network layout','Bounded force ordering is packed into measured, nonoverlapping cells.','GraphOptions','''
from unchartable import Figure, TypedDiagram, DiagramNode, DiagramEdge
model = TypedDiagram(tuple(DiagramNode(str(i),f'Node {i}') for i in range(9)),tuple(DiagramEdge(str(i),str((i+1)%9)) for i in range(9)),layout='network',show_relation_labels=False)
figure = Figure(model,1600,1200)
''')
add('grouped-regions','diagrams','Groups within oriented regions','Flat groups remain inside their declared region; arrows cross region boundaries.','DiagramRegion','''
from unchartable import Figure, TypedDiagram, DiagramNode, DiagramEdge, DiagramGroup, DiagramRegion
model = TypedDiagram(tuple(DiagramNode(x,x.upper(),kind='process') for x in ('a','b','c','d','e','f')),tuple(DiagramEdge(a,b,'flow') for a,b in (('a','b'),('b','c'),('c','d'),('d','e'),('e','f'))),kind='flow',groups=(DiagramGroup('g','Pair',('a','b')),),regions=(DiagramRegion('r1','Input',('a','b')),DiagramRegion('r2','Process',('c','d')),DiagramRegion('r3','Output',('e','f'))),region_orientation='vertical',show_relation_labels=False)
figure = Figure(model,1800,2400)
''')

add('studio-routing','diagrams','Measured stereo recording','Two microphones, acoustic distances and electrical channel labels share measured routes.','GraphPlan','''
from unchartable import *
output=GraphPort('out','out','signal')
incoming=GraphPort('in','in','signal')
model = DirectedGraph((
    GraphNode('source','Instrument',(output,),symbol='violin'),
    GraphNode('near','Near microphone',(incoming,output),symbol='recording-mic'),
    GraphNode('far','Room microphone',(incoming,output),symbol='recording-mic'),
    GraphNode('console','Stereo console',(GraphPort('left','in','L'),GraphPort('right','in','R'),output),symbol='processor-mixer'),
    GraphNode('master','Master',(incoming,),symbol='output-speaker'),
    ),(GraphEdge('source','out','near','in',style='acoustic',label='0.5 m'),GraphEdge('source','out','far','in',style='acoustic',label='3 m'),GraphEdge('near','out','console','left',label='L'),GraphEdge('far','out','console','right',label='R'),GraphEdge('console','out','master','in',label='stereo')),title='Two microphones and a stereo console')
figure = Figure(model,1900,1450)
''')
