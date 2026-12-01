"""Proposed diagram hierarchy, drawn with Unchartable scene primitives."""
from pathlib import Path as FilePath
from pyiv import get_injector
from unchartable import ChartConfig, PillowChartConfig, FigureService
from unchartable.scene import Scene, Rectangle, Text, Polyline
from unchartable.graph_layout import outlined_line

BG='#f5f7fc';INK='#243653';BLUE='#789de7';OUTLINE='#344e7a'
items=[Rectangle(0,0,1500,940,BG),Text(56,36,'One graph foundation. Distinct visual vocabularies.',INK,28),
       Text(56,78,'Proposed Unchartable model hierarchy', '#63738b',16),
       Rectangle(1080,190,365,590,'#e9eef7',radius=22),Text(1110,216,'SHARED COMPONENTS',INK,15)]

def line(points,color=BLUE,outline=OUTLINE):
    items.extend(outlined_line([Polyline(points,color,3.5)],outline,1))

def inherit(child,parent):
    x,y=child;px,py=parent
    bend=(y+py)/2
    line(((x,y),(x,bend),(px,bend),(px,py+18)))
    # UML generalization: hollow triangle points toward the parent.
    items.append(Polyline(((px,py),(px-10,py+18),(px+10,py+18),(px,py)),OUTLINE,2,fill=BG,closed=True))

def card(cx,y,title,subtitle,width=280,accent=BLUE):
    x=cx-width/2
    items.extend((Rectangle(x,y+4,width,90,'#dfe6f2',radius=14),
                  Rectangle(x,y,width,90,'#ffffff',radius=14),Rectangle(x+18,y+20,4,48,accent,radius=2),
                  Text(cx,y+21,title,INK,18,'middle'),Text(cx,y+53,subtitle,'#63738b',13,'middle')))

inherit((550,300),(550,240))
inherit((330,490),(550,390))
inherit((830,490),(550,390))
inherit((175,700),(330,580))
inherit((485,700),(330,580))
inherit((830,700),(830,580))
# Composition edges originate at GraphDiagram; diamonds stay at the owner.
for y in (330,500,670):
    line(((708,345),(1025,345),(1025,y),(1120,y)), '#a4b6cf','#637998')
items.append(Polyline(((690,345),(701,337),(712,345),(701,353),(690,345)),OUTLINE,1,fill=OUTLINE,closed=True))
card(550,150,'Diagram','Composable visual model')
card(550,300,'GraphDiagram','Topology, layout and styling')
card(330,490,'StructuralDiagram','Types, ownership and containment')
card(830,490,'FlowDiagram','Directed paths and transitions')
card(175,700,'ClassDiagram','Classes and relationships',280,'#9a85c8')
card(485,700,'StudioStructureDiagram','Devices and room membership',300,'#9a85c8')
card(830,700,'AudioRoutingDiagram','Ports and signal flow',300,'#60a99a')
card(1260,285,'Node','Shape, compartments and ports',280)
card(1260,455,'Edge','Relationship and end markers',280)
card(1260,625,'Group','Containment and layout scope',280)
items.extend((Text(56,840,'Hollow triangle: inherits from parent',INK,14),
              Text(56,870,'Filled diamond: owns shared components',INK,14),
              Text(750,840,'Submediant supplies domain models through adapters.', '#63738b',14),
              Text(750,870,'This is a design illustration; UML layout is not implemented yet.', '#63738b',14)))
scene=Scene(1500,940,tuple(items))
out=FilePath('build/diagrams');out.mkdir(parents=True,exist_ok=True)
for config,ext in ((ChartConfig,'svg'),(PillowChartConfig,'png')):
    renderer=get_injector(config).inject(FigureService).renderer
    (out/f'model-hierarchy.{ext}').write_bytes(renderer.render(scene).data)
