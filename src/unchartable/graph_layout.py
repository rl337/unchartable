"""Measured schematic layout with explicit ports, arrows and monochrome line styles."""
from dataclasses import dataclass
import math
from .directed_graph import ConnectionStyle
from .graph_routing import route
from .schematic_symbols import SchematicSymbols
from .renderers.base import Renderer
from .scene import Scene, Group, Rectangle, Circle, Text, Polyline
from .widget_skin import WidgetSkin


@dataclass(frozen=True)
class GraphOptions:
    column_gap: int = 100
    row_gap: int = 64

    def __post_init__(self):
        if any(type(v) is not int or v<40 for v in (self.column_gap,self.row_gap)):
            raise ValueError('Graph gaps must be integers of at least 40 pixels')


@dataclass(frozen=True)
class GraphPlan:
    boxes: tuple
    anchors: tuple
    routes: tuple


def styled_line(points,style,color,background,line_scale=1):
    width=(3.5 if style==ConnectionStyle.BUS else 1.8)*line_scale
    if style==ConnectionStyle.RECORDED:
        # Paired rails with an open centre; the arrow denotes direction.
        return [Polyline(points,color,5*line_scale),Polyline(points,background,1.6*line_scale)]
    pattern={ConnectionStyle.ACOUSTIC:(2,7),ConnectionStyle.MUSIC:(14,6),ConnectionStyle.CONTROL:(12,4,2,4)}.get(style)
    if pattern is None:return [Polyline(points,color,width)]
    pattern=tuple(value*line_scale for value in pattern)
    items=[];index=0;remaining=pattern[0]
    for a,b in zip(points,points[1:]):
        length=math.dist(a,b)
        if not length:continue
        travelled=0
        while travelled<length-1e-9:
            step=min(remaining,length-travelled)
            if index%2==0:
                start=tuple(a[k]+(b[k]-a[k])*travelled/length for k in (0,1))
                end=tuple(a[k]+(b[k]-a[k])*(travelled+step)/length for k in (0,1))
                items.append(Polyline((start,end),color,width))
            travelled+=step;remaining-=step
            if remaining<1e-9:index=(index+1)%len(pattern);remaining=pattern[index]
    return items


class GraphLayout:
    def __init__(self, renderer: Renderer, symbols: SchematicSymbols, options: GraphOptions, skin: WidgetSkin):
        self.renderer=renderer;self.symbols=symbols;self.options=options;self.skin=skin

    def plan(self,graph,width,height):
        sizes={}
        for node in graph.nodes:
            if node.symbol:self.symbols.resolve(node.symbol)
            port_width=max((self.renderer.measure_text(p.label or p.id,12) for p in node.ports),default=0)
            w=math.ceil(max(190,self.renderer.measure_text(node.label,16)+28,2*port_width+36))
            count=max(sum(p.direction=='in' for p in node.ports),sum(p.direction=='out' for p in node.ports))
            sizes[node.id]=(w,126+count*22)
        placements={}
        if graph.nodes[0].position is not None:
            placements={n.id:n.position for n in graph.nodes}
        else:
            pending={n.id for n in graph.nodes};rank={}
            while pending:
                ready=[n.id for n in graph.nodes if n.id in pending and all(e.source in rank for e in graph.edges if e.target==n.id)]
                if not ready:raise ValueError('Automatic layout requires a DAG; provide explicit positions for feedback graphs')
                for name in ready:
                    rank[name]=max((rank[e.source]+1 for e in graph.edges if e.target==name),default=0)
                    pending.remove(name)
            x=24
            for column in range(max(rank.values())+1):
                names=[n.id for n in graph.nodes if rank[n.id]==column];y=64
                for name in names:
                    placements[name]=(x,y);y+=sizes[name][1]+self.options.row_gap
                x+=max(sizes[name][0] for name in names)+self.options.column_gap
        boxes=tuple((n.id,*placements[n.id],*sizes[n.id]) for n in graph.nodes)
        for i,(_,x,y,w,h) in enumerate(boxes):
            if x<16 or y<54 or x+w>width-16 or y+h>height-70:
                raise ValueError('Graph does not fit at readable size; enlarge the figure or author a smaller view')
            for _,a,b,c,d in boxes[:i]:
                if x<a+c+16 and a<x+w+16 and y<b+d+16 and b<y+h+16:
                    raise ValueError('Graph nodes overlap or leave insufficient routing clearance')
        anchors={}
        for node in graph.nodes:
            x,y=placements[node.id];w,h=sizes[node.id]
            for direction in ('in','out'):
                for i,p in enumerate(p for p in node.ports if p.direction==direction):
                    anchors[(node.id,p.id)]=(x if direction=='in' else x+w,y+126+i*22)
        obstacles=tuple((x-7,y-7,w+14,h+14) for _,x,y,w,h in boxes)
        used=[];routes=[]
        for edge in graph.edges:
            a,b=anchors[(edge.source,edge.source_port)],anchors[(edge.target,edge.target_port)]
            start,end=(a[0]+16,a[1]),(b[0]-16,b[1])
            middle=route(start,end,obstacles,width,height-54,used)
            points=(a,*middle,b)
            used.extend(zip(points,points[1:]));routes.append(points)
        return GraphPlan(boxes,tuple(anchors.items()),tuple(routes))

    def build(self,graph,width,height):
        plan=self.plan(graph,width,height)
        paint=self.skin.schematic_style();ink=paint.foreground;bg=paint.background
        scale=paint.line_scale
        if self.renderer.measure_text(graph.title,22)>width-48:raise ValueError('Graph title does not fit')
        items=[Rectangle(0,0,width,height,bg),Text(24,16,graph.title,ink,22)]
        anchors=dict(plan.anchors)
        for edge,points in zip(graph.edges,plan.routes):
            # The later edge has a background halo: crossings have a gap, never a junction dot.
            items.append(Polyline(points,bg,max(8,5*scale+3)))
            items.extend(styled_line(points,edge.style,ink,bg,scale))
            x,y=points[-1]
            arrow=max(8,4*paint.stroke_width)
            items.append(Polyline(((x-arrow,y-arrow/2),(x,y),(x-arrow,y+arrow/2)),ink,paint.stroke_width))
        for node,(_,x,y,w,h) in zip(graph.nodes,plan.boxes):
            items.extend((Rectangle(x,y,w,h,paint.border,radius=8),Rectangle(x+paint.border_width,y+paint.border_width,w-2*paint.border_width,h-2*paint.border_width,bg,radius=max(0,8-paint.border_width)),Text(x+w/2,y+12,node.label,ink,16,'middle')))
            if node.symbol:
                items.append(Group(self.symbols.geometry(node.symbol,style=paint),x+(w-64)/2,y+40))
            else:
                items.append(Text(x+w/2,y+62,'Block',ink,14,'middle'))
            for port in node.ports:
                px,py=anchors[(node.id,port.id)]
                items.append(Circle(px,py,max(3,paint.stroke_width*1.5),ink))
                items.append(Text(px+(10 if port.direction=='in' else -10),py-6,port.label or port.id,ink,12,'start' if port.direction=='in' else 'end'))
        # Place edge labels in free horizontal spans, never on top of node boxes.
        label_boxes=[]
        for edge,points in zip(graph.edges,plan.routes):
            if not edge.label:continue
            tw=self.renderer.measure_text(edge.label,12)+10
            for a,b in sorted(zip(points,points[1:]),key=lambda pair:-math.dist(*pair)):
                if a[1]!=b[1] or abs(a[0]-b[0])<tw:continue
                x=(a[0]+b[0]-tw)/2;y=a[1]-19
                if any(x<bx+bw and bx<x+tw and y<by+bh and by<y+17 for bx,by,bw,bh in [*(box[1:] for box in plan.boxes),*label_boxes]):continue
                label_boxes.append((x,y,tw,17));items.extend((Rectangle(x,y,tw,17,bg),Text(x+5,y+2,edge.label,ink,12)));break
            else:raise ValueError('Connection label has no clear space; increase graph gaps or shorten the label')
        styles=tuple(dict.fromkeys(e.style for e in graph.edges));x=24
        for style in styles:
            caption=style.value;needed=64+self.renderer.measure_text(caption,12)
            if x+needed>width-16:raise ValueError('Connection legend does not fit; use a wider figure')
            items.extend(styled_line(((x,height-28),(x+40,height-28)),style,ink,bg,scale))
            items.append(Text(x+48,height-34,caption,ink,12));x+=needed
        return Scene(width,height,tuple(items))
