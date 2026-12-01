"""Measured schematic layout with explicit ports, arrows and monochrome line styles."""
from dataclasses import dataclass
import math
from .directed_graph import ConnectionStyle
from .graph_routing import route
from .schematic_symbols import SchematicSymbols
from .renderers.base import Renderer
from .scene import Scene, Group, Rectangle, Circle, Text, Polyline
from .widget_skin import WidgetSkin
from .connection_skin import ConnectionSkin, styled_line, outlined_line
from .node_shapes import NodeShape


@dataclass(frozen=True)
class GraphOptions:
    """Spacing policy for automatically laid-out graph nodes.

    Parameters and behaviour
    ------------------------
    column_gap defaults to 100; row_gap defaults to 64 scene units. Both must
    be integers of at least 40. Supply an instance through
    ChartConfig.get_graph_options(). Explicit positions bypass automatic placement
    but still undergo bounds and routing-clearance validation.

    Examples
    --------
    >>> from unchartable import GraphOptions
    >>> GraphOptions(column_gap=120).column_gap
    120
    """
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




class GraphLayout:
    """Injected diagram measurement and routing extension point.

    Parameters and behaviour
    ------------------------
    renderer, symbols, options, skin and connections are injected dependencies.
    Obtain the configured instance from create_figure_service().graphs rather
    than assembling these manually. plan() resolves boxes, anchors and routes;
    build() returns a Scene. Automatic placement requires an acyclic graph;
    provide explicit node positions for feedback edges. Invalid layouts raise
    ValueError. Replace via ChartConfig.get_graph_layout_class().

    Examples
    --------
    >>> from unchartable import GraphLayout, create_figure_service
    >>> isinstance(create_figure_service().graphs, GraphLayout)
    True
    """
    def __init__(self, renderer: Renderer, symbols: SchematicSymbols, options: GraphOptions, skin: WidgetSkin, connections: ConnectionSkin):
        self.renderer=renderer;self.symbols=symbols;self.options=options;self.skin=skin;self.connections=connections

    def plan(self,graph,width,height):
        sizes={}
        for node in graph.nodes:
            if node.symbol:self.symbols.resolve(node.symbol)
            port_width=max((self.renderer.measure_text(p.label or p.id,12) for p in node.ports),default=0)
            w=math.ceil(max(190,self.renderer.measure_text(node.label,16)+28,2*port_width+36))
            count=max(sum(p.direction=='in' for p in node.ports),sum(p.direction=='out' for p in node.ports))
            sizes[node.id]=(node.shape or NodeShape()).measure(self.renderer.measure_text(node.label,16),port_width+self.connections.port_inset(),count)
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
                ports=tuple(p for p in node.ports if p.direction==direction)
                for i,p in enumerate(ports):
                    px,py=(node.shape or NodeShape()).anchor(w,h,direction,i,len(ports))
                    anchors[(node.id,p.id)]=(x+px,y+py)
        paint=self.skin.schematic_style()
        outline=paint.edge_outline_width if paint.edge_outline is not None else 0
        clearance=math.ceil(max(7,self.connections.clearance(paint)))
        obstacles=tuple((x-clearance,y-clearance,w+2*clearance,h+2*clearance) for _,x,y,w,h in boxes)
        used=[];routes=[]
        for edge in graph.edges:
            a,b=anchors[(edge.source,edge.source_port)],anchors[(edge.target,edge.target_port)]
            lead=max(16,clearance+3,self.connections.terminal_lead())
            if a[1]==b[1] and b[0]>a[0]:
                lead=min(lead,(b[0]-a[0])/2)
            sx,sy=placements[edge.source];tx,ty=placements[edge.target]
            start,end=(sx+sizes[edge.source][0]+lead,a[1]),(tx-lead,b[1])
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
            items.extend(self.connections.geometry(points,edge.style,paint))
        for node,(_,x,y,w,h) in zip(graph.nodes,plan.boxes):
            shape=node.shape or NodeShape()
            if node.shape is None:
                from dataclasses import replace
                items.extend(replace(item,x=item.x+x,y=item.y+y) for item in shape.geometry(node.label,w,h,paint))
            else:
                items.append(Group(shape.geometry(node.label,w,h,paint),x,y))
            if node.symbol:
                from dataclasses import replace
                ox,oy=shape.symbol_origin(w,h)
                items.append(Group(self.symbols.geometry(node.symbol,style=replace(paint,foreground=shape.port_color(paint))),x+ox,y+oy))
            elif node.shape is None:
                items.append(Text(x+w/2,y+62,'Block',ink,14,'middle'))
            for port in node.ports:
                px,py=anchors[(node.id,port.id)]
                color=shape.port_color(paint)
                items.append(Circle(px,py,max(3,paint.stroke_width*1.5),color))
                inset=10+self.connections.port_inset()
                items.append(Text(px+(inset if port.direction=='in' else -inset),py-6,port.label or port.id,color,12,'start' if port.direction=='in' else 'end'))
        for edge,points in zip(graph.edges,plan.routes):
            items.extend(self.connections.node_overlay(points,edge.style,paint))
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
            items.extend(self.connections.geometry(((x,height-28),(x+40,height-28)),style,paint,terminal=False))
            items.append(Text(x+48,height-34,caption,ink,12));x+=needed
        return Scene(width,height,tuple(items))
