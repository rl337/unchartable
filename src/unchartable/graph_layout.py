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
    but still undergo bounds and routing-clearance validation. direction is
    LR/RL/TB/BT; algorithm is hierarchy or network. Network uses seeded force
    ordering followed by measured grid packing, with 1–200 iterations (default
    80). max_nodes/max_edges may lower the hard admission bounds of 60/120.
    These bounds are admission limits, not a guarantee that every graph fits
    every canvas; enlarge the figure when measured bounds require it.

    Examples
    --------
    >>> from unchartable import GraphOptions
    >>> GraphOptions(column_gap=120).column_gap
    120
    """
    column_gap: int = 100
    row_gap: int = 64
    direction: str = 'LR'
    algorithm: str = 'hierarchy'
    seed: int = 0
    iterations: int = 80
    max_nodes: int = 60
    max_edges: int = 120

    def __post_init__(self):
        if self.direction not in ('LR','RL','TB','BT') or self.algorithm not in ('hierarchy','network'):raise ValueError('Invalid layout policy')
        if type(self.seed) is not int or type(self.iterations) is not int or not 1<=self.iterations<=200:raise ValueError('Network layout needs integer seed and 1–200 iterations')
        if type(self.max_nodes) is not int or not 1<=self.max_nodes<=60 or type(self.max_edges) is not int or not 0<=self.max_edges<=120:raise ValueError('Layout limits must be within 60 nodes/120 edges')
        if any(type(v) is not int or v<40 for v in (self.column_gap,self.row_gap)):
            raise ValueError('Graph gaps must be integers of at least 40 pixels')


@dataclass(frozen=True)
class GraphPlan:
    """Immutable measured graph output with source identifiers and caption bounds.

    boxes contains (node_id,x,y,w,h); anchors maps (node_id,port_id) to coordinates.
    routes follows edge order; edge_ids retains each endpoint tuple. labels holds
    (edge_index, Text, bounds). extent is the required readable canvas extent.
    Rendering uses this same plan, so manifests do not need to inspect pixels.

    >>> from unchartable import GraphPlan
    >>> GraphPlan((),(),()).routes
    ()
    """
    boxes: tuple
    anchors: tuple
    routes: tuple
    labels: tuple = ()
    edge_ids: tuple = ()
    extent: tuple = (0,0)




class GraphLayout:
    """Injected diagram measurement and routing extension point.

    Parameters and behaviour
    ------------------------
    renderer, symbols, options, skin and connections are injected dependencies.
    Obtain the configured instance from create_figure_service().graphs rather
    than assembling these manually. plan() resolves boxes, anchors and routes;
    build() returns a Scene. Automatic placement supports feedback through SCC ranking or a bounded network
    policy. Explicit positions bypass placement. Invalid layouts raise
    ValueError. Replace via ChartConfig.get_graph_layout_class().

    Examples
    --------
    >>> from unchartable import GraphLayout, create_figure_service
    >>> isinstance(create_figure_service().graphs, GraphLayout)
    True
    """
    def __init__(self, renderer: Renderer, symbols: SchematicSymbols, options: GraphOptions, skin: WidgetSkin, connections: ConnectionSkin):
        self.renderer=renderer;self.symbols=symbols;self.options=options;self.skin=skin;self.connections=connections

    def capabilities(self):
        return dict(directions=('LR','TB','BT','RL'),algorithms=('hierarchy','network'),
                    max_nodes=self.options.max_nodes,max_edges=self.options.max_edges,
                    seed=self.options.seed,iterations=self.options.iterations)

    def plan(self,graph,width,height):
        if len(graph.nodes)>self.options.max_nodes or len(graph.edges)>self.options.max_edges:raise ValueError('Graph exceeds configured layout limits')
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
            from .layout_policy import place
            from dataclasses import replace
            gap=max(self.options.column_gap,max((self.renderer.measure_text(e.label,12)+70 for e in graph.edges if e.label),default=0))
            policy=replace(self.options,column_gap=math.ceil(gap))
            local=place([n.id for n in graph.nodes],sizes,[(e.source,e.target) for e in graph.edges],policy,graph.direction,graph.layout)
            placements={name:(24+x,64+y) for name,(x,y) in local.items()}
        boxes=tuple((n.id,*placements[n.id],*sizes[n.id]) for n in graph.nodes)
        for i,(_,x,y,w,h) in enumerate(boxes):
            if x<16 or y<54 or x+w>width-16 or y+h>height-70:
                required=(math.ceil(max(placements[n.id][0]+sizes[n.id][0] for n in graph.nodes)+16),math.ceil(max(placements[n.id][1]+sizes[n.id][1] for n in graph.nodes)+70))
                raise ValueError(f'Graph needs at least {required[0]} by {required[1]} units for measured bodies; enlarge figure')
            for _,a,b,c,d in boxes[:i]:
                if x<a+c+16 and a<x+w+16 and y<b+d+16 and b<y+h+16:
                    raise ValueError('Graph nodes overlap or leave insufficient routing clearance')
        anchors={};normals={}
        for node in graph.nodes:
            x,y=placements[node.id];w,h=sizes[node.id]
            for direction in ('in','out'):
                ports=tuple(p for p in node.ports if p.direction==direction)
                for i,p in enumerate(ports):
                    if p.anchor is None:
                        px,py=(node.shape or NodeShape()).anchor(w,h,direction,i,len(ports));normal=(-1,0) if direction=='in' else (1,0)
                    else:
                        px,py=p.anchor[0]*w,p.anchor[1]*h
                        normal=p.normal or ((-1,0) if p.anchor[0]==0 else (1,0) if p.anchor[0]==1 else (0,-1) if p.anchor[1]==0 else (0,1))
                    anchors[(node.id,p.id)]=(x+px,y+py);normals[(node.id,p.id)]=normal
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
            na=normals[(edge.source,edge.source_port)];nb=normals[(edge.target,edge.target_port)]
            start=tuple(a[i]+lead*na[i] for i in (0,1));end=tuple(b[i]+lead*nb[i] for i in (0,1))
            middle=route(start,end,obstacles,width,height-54,used)
            points=(a,*middle,b)
            used.extend(zip(points,points[1:]));routes.append(points)
        from .edge_labels import caption
        occupied=[box[1:] for box in boxes];labels=[]
        for i,(edge,points) in enumerate(zip(graph.edges,routes)):
            if edge.label:
                item,box=caption(self.renderer,edge.label,points,occupied,routes,width,height,paint.foreground)
                labels.append((i,item,box));occupied.append(box)
        extent=(math.ceil(max([x+w for x,y,w,h in occupied]+[x for points in routes for x,y in points])+16),math.ceil(max([y+h for x,y,w,h in occupied]+[y for points in routes for x,y in points])+70))
        return GraphPlan(boxes,tuple(anchors.items()),tuple(routes),tuple(labels),tuple((e.source,e.source_port,e.target,e.target_port) for e in graph.edges),extent)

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
                normal=port.normal or ((-1,0) if port.anchor[0]==0 else (1,0) if port.anchor[0]==1 else (0,-1) if port.anchor[1]==0 else (0,1)) if port.anchor is not None else ((-1,0) if port.direction=='in' else (1,0))
                if normal[0]:
                    items.append(Text(px-inset*normal[0],py-6,port.label or port.id,color,12,'start' if normal[0]<0 else 'end'))
                else:
                    items.append(Text(px,py+(inset if normal[1]<0 else -inset-12),port.label or port.id,color,12,'middle'))
        for edge,points in zip(graph.edges,plan.routes):
            items.extend(self.connections.node_overlay(points,edge.style,paint))
        for _,item,box in plan.labels:
            items.append(item)
        styles=tuple(dict.fromkeys(e.style for e in graph.edges));x=24
        for style in styles:
            caption=style.value;needed=64+self.renderer.measure_text(caption,12)
            if x+needed>width-16:raise ValueError('Connection legend does not fit; use a wider figure')
            items.extend(self.connections.geometry(((x,height-28),(x+40,height-28)),style,paint,terminal=False))
            items.append(Text(x+48,height-34,caption,ink,12));x+=needed
        return Scene(width,height,tuple(items))
