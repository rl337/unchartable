"""Measured typed cards and boundary-aware routes using the shared graph router."""
import math
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from .scene import Scene, Rectangle, Text, Group, Path, Polyline
from .graph_routing import route, clear_segment
from .connection_curves import BezierRoute
from .connection_skin import styled_line
from .directed_graph import ConnectionStyle
from .radial_charts import arc
from .typography import font, measure as measure_text, text as styled_text, role_spec


def intersects(a,b,pad=0):
    x,y,w,h=a;u,v,s,t=b
    return x<u+s+pad and u<x+w+pad and y<v+t+pad and v<y+h+pad


def rotated_label(renderer,text,x,y,angle,ink,spec=None):
    spec=spec or dict(size=14,family='sans-serif',weight=400,style='normal')
    run=renderer.text_layout.shape(text,spec['size'],spec['family'],weight=spec['weight'],style=spec['style'],font_path=getattr(getattr(renderer,'options',None),'font_path',None))
    radians=math.radians(angle);c=math.cos(radians);s=math.sin(radians)
    pen=RecordingPen(); run.draw(TransformPen(pen,(c,s,-s,c,x,y)), -run.width/2,0)
    commands=[]
    for op,points in pen.value:
        if op=='endPath': continue
        commands.append(({'moveTo':'M','lineTo':'L','curveTo':'C','qCurveTo':'Q','closePath':'Z'}[op],*(v for p in points for v in p)))
    from fontTools.pens.boundsPen import BoundsPen
    bounds=BoundsPen(None);pen.replay(bounds)
    l,t,r,b=bounds.bounds or (x,y,x,y)
    return Path(tuple(commands),fill=ink),(l-5,t-5,r-l+10,b-t+10)


def title_font(paint):
    spec=(paint.typography or {}).get('title',dict(size=22,family='sans-serif',weight=400,style='normal'))
    return {k:spec[k] for k in ('size','family','weight','style')}

def node_type(paint,node):
    role='card' if node.kind in ('class','interface','provider') else 'diagram'
    return (paint.typography or {}).get(role,dict(family='sans-serif',size=16,weight=400,style='normal',line_height=1.6))


def measure(node,renderer,paint):
    spec=node_type(paint,node);size=spec['size'];scale=size/16
    def width(text,font_size):return renderer.text_layout.shape(text,font_size,spec['family'],weight=spec['weight'],style=spec['style']).width
    lines=(node.label,*node.fields,*node.methods,'scope: '+node.scope if node.scope else '', 'qualifier: '+node.qualifier if node.qualifier else '')
    width=max(150,math.ceil(max(width(t,size if i==0 else 13*scale) for i,t in enumerate(lines))+36))
    software=node.kind in ('class','interface','provider')
    leading=max(16,23*spec['line_height']/1.6)
    height=(64+leading*(len(node.fields)+len(node.methods))+ (leading if node.scope else 0)+(leading if node.qualifier else 0))*scale
    if not software: height=max(70,70*scale)
    if (node.shape or node.kind)=='decision': width*=1.4;height=max(110,110*scale)
    return width,height


def node_items(node,box,paint):
    from dataclasses import replace
    if node.selected:paint=replace(paint,border=paint.selection or paint.accent)
    x,y,w,h=box;ink=paint.foreground;bg=paint.background
    appearance=node.shape or node.kind
    bg=(paint.role_fills or {}).get(appearance,bg)
    if paint.role_fills:
        from .skin_styles import readable
        ink=readable(ink,bg)
    spec=node_type(paint,node);scale=spec['size']/16
    leading=max(16,23*spec['line_height']/1.6)*scale
    def text(x,y,value,size,anchor='start'):
        return Text(x,y,value,ink,size*scale,anchor,family=spec['family'],weight=spec['weight'],style=spec['style'])
    if appearance=='decision': points=((w/2,0),(w,h/2),(w/2,h),(0,h/2))
    elif appearance=='input': points=((18,0),(w,0),(w-18,h),(0,h))
    else: points=None
    if points: body=(Polyline(points,paint.border,paint.border_width,bg,True),)
    else:
        radius=h/2 if appearance=='terminator' else paint.corner_radius
        body=(Rectangle(0,0,w,h,paint.border,radius=radius),Rectangle(paint.border_width,paint.border_width,w-2*paint.border_width,h-2*paint.border_width,bg,radius=max(0,radius-paint.border_width)))
    if appearance=='subroutine': body=(*body,Polyline(((10,0),(10,h)),ink,1.5),Polyline(((w-10,0),(w-10,h)),ink,1.5))
    if node.kind in ('class','interface','provider'):
        stereotype=('abstract ' if node.abstract else '')+node.kind
        content=[text(w/2,8,stereotype,11,'middle'),text(w/2,27*scale,node.label,16,'middle')]
        at=56*scale
        for lines in (node.fields,node.methods):
            if lines:
                content.append(Polyline(((0,at-5),(w,at-5)),paint.separator or ink,paint.border_width))
                for line in lines: content.append(text(12,at,line,13));at+=leading
        for prefix,value in (('scope',node.scope),('qualifier',node.qualifier)):
            if value: content.append(text(12,at,f'{prefix}: {value}',13));at+=leading
    else: content=[text(w/2,h/2-9*scale,node.label,16,'middle')]
    return Group((*body,*content),x,y)


def plan_typed(diagram,layout,width,height,*,with_labels=False):
    if len(diagram.nodes)>layout.options.max_nodes or len(diagram.edges)>layout.options.max_edges:raise ValueError('Diagram exceeds configured layout limits')
    renderer=layout.renderer; sizes={n.id:measure(n,renderer,layout.skin.schematic_style()) for n in diagram.nodes}
    boundary_spec=role_spec(layout.skin,'caption')
    # Reserve group titles before placement so downstream routing sees the space.
    for group in diagram.groups:
        name=group.nodes[0];w,h=sizes[name]
        sizes[name]=(max(w,measure_text(renderer,group.label,boundary_spec)),h)
    positions={}; boundaries=[]; label_boxes=[]; boundary_ink=[];frames=[]
    dotted=diagram.boundary_style=='paired-dotted'
    paint=layout.skin.schematic_style()
    if renderer.text_layout.shape(diagram.title,**title_font(paint)).width>width-48: raise ValueError('Diagram title does not fit')
    if diagram.regions:
        n=len(diagram.regions)
        if diagram.region_layout=='paired':
            columns=min(2,n) if diagram.region_orientation=='horizontal' else 1;rows=math.ceil(n/columns);cw=(width-48)/columns;ch=(height-104)/rows
            for i,region in enumerate(diagram.regions):
                x=24+(i%columns)*cw;y=64+(i//columns)*ch
                frames.append(dict(kind='rect',x=x,y=y,w=cw,h=ch))
                if not dotted:boundaries.append(Path((('M',x,y),('L',x+cw,y),('L',x+cw,y+ch),('L',x,y+ch),('Z',)),fill=(paint.role_fills or {}).get('region'),stroke=paint.border,width=paint.border_width))
                text,box=rotated_label(renderer,region.label,x+cw/2,y+14,region.label_angle,paint.foreground,boundary_spec)
                if not dotted:boundary_ink.append(text);label_boxes.append(box)
                from .layout_policy import contained
                from dataclasses import replace
                local_groups=tuple(g for g in diagram.groups if set(g.nodes)<=set(region.nodes))
                local_arcs=[(e.source,e.target) for e in diagram.edges if e.source in region.nodes and e.target in region.nodes]
                # Try both measured orientations; region orientation controls
                # the cells, while member packing follows available space.
                candidates=[]
                for orientation in ('TB','LR'):
                    candidate=contained(list(region.nodes),sizes,local_arcs,local_groups,replace(layout.options,row_gap=110,column_gap=180),direction=orientation)
                    extent=(max(candidate[k][0]+sizes[k][0] for k in region.nodes),max(candidate[k][1]+sizes[k][1] for k in region.nodes))
                    candidates.append((max(extent[0]/(cw-96),extent[1]/max(1,ch-150)),candidate))
                local=min(candidates,key=lambda v:v[0])[1]
                local_width=max(local[name][0]+sizes[name][0] for name in region.nodes)
                start_y=y+max(70,box[1]+box[3]-y+40)
                for name in region.nodes:
                    w,h=sizes[name];px,py=local[name];positions[name]=(x+(cw-local_width)/2+px,start_y+py)
                    if local_width>cw-96 or start_y+py+h>y+ch-48:raise ValueError(f'Region {region.id} needs at least {local_width+96:g} width and {py+h+150:g} height; enlarge figure')

        else:
            cx=width/2;cy=(height+40)/2;radius=min(width/2-30,(height-100)/2)
            for i,region in enumerate(diagram.regions):
                a=-math.pi/2+i*2*math.pi/n;b=a+2*math.pi/n;middle=(a+b)/2
                frames.append(dict(kind='radial',cx=cx,cy=cy,r=radius,a=a,b=b))
                if not dotted:boundaries.append(Path((('M',cx,cy),('L',cx+radius*math.cos(a),cy+radius*math.sin(a)),*arc(cx,cy,radius,a,b),('Z',)),fill=(paint.role_fills or {}).get('region'),stroke=paint.border,width=paint.border_width))
                lx=cx+.9*radius*math.cos(middle);ly=cy+.9*radius*math.sin(middle)
                text,box=rotated_label(renderer,region.label,lx,ly,region.label_angle,paint.foreground,boundary_spec)
                if not dotted:boundary_ink.append(text);label_boxes.append(box)
                from .layout_policy import contained
                local_groups=tuple(g for g in diagram.groups if set(g.nodes)<=set(region.nodes))
                local_arcs=[(e.source,e.target) for e in diagram.edges if e.source in region.nodes and e.target in region.nodes]
                local=contained(list(region.nodes),sizes,local_arcs,local_groups,layout.options,direction='LR')
                lw=max(local[k][0]+sizes[k][0] for k in region.nodes)
                lh=max(local[k][1]+sizes[k][1] for k in region.nodes)
                for name in region.nodes:
                    w,h=sizes[name];px,py=local[name]
                    x=cx+.53*radius*math.cos(middle)-lw/2+px
                    y=cy+.53*radius*math.sin(middle)-lh/2+py
                    positions[name]=(x,y)
                    margin=48 if any(name in g.nodes for g in local_groups) else 24
                    for qx,qy in ((x-margin,y-margin),(x+w+margin,y-margin),(x-margin,y+h+margin),(x+w+margin,y+h+margin)):
                        angle=(math.atan2(qy-cy,qx-cx)-a)%(2*math.pi)
                        if math.hypot(qx-cx,qy-cy)>radius-12 or angle>b-a:raise ValueError('Radial region cannot fit measured groups; enlarge or use paired regions')
    elif diagram.nodes[0].position is not None: positions={n.id:n.position for n in diagram.nodes}
    else:
        arcs=[(e.target,e.source) if e.relation in ('inheritance','implementation') else (e.source,e.target) for e in diagram.edges]
        from .layout_policy import contained
        from dataclasses import replace
        gap=max(150,layout.options.column_gap,max((measure_text(renderer,e.label or (e.relation if diagram.show_relation_labels else ''),role_spec(layout.skin,'caption',12))+80 for e in diagram.edges),default=0))
        policy=replace(layout.options,column_gap=math.ceil(gap),row_gap=max(110,layout.options.row_gap))
        local=contained([n.id for n in diagram.nodes],sizes,arcs,diagram.groups,policy,diagram.direction,diagram.layout)
        positions={name:(56+x,110+y) for name,(x,y) in local.items()}
    boxes={name:(*positions[name],*sizes[name]) for name in positions}
    group_boxes=[]
    for group in diagram.groups:
        members=[boxes[name] for name in group.nodes]
        x=min(b[0] for b in members)-24;y=min(b[1] for b in members)-44
        right=max(b[0]+b[2] for b in members)+24;bottom=max(b[1]+b[3] for b in members)+24
        box=(x,y,right-x,bottom-y)
        if any(intersects(box,b) for name,b in boxes.items() if name not in group.nodes): raise ValueError('Group boundary encloses unrelated nodes; adjust positions')
        if any(intersects(box,old) for old in group_boxes): raise ValueError('Group boundaries overlap; adjust positions')
        group_boxes.append(box)
        if dotted:
            from .diagram_boundaries import dotted_box
            boundaries.extend(dotted_box(box,paint.foreground,paint.stroke_width))
        else:boundaries.append(Path((('M',x,y),('L',right,y),('L',right,bottom),('L',x,bottom),('Z',)),fill=(paint.role_fills or {}).get('group'),stroke=paint.border,width=paint.border_width))
        tw=measure_text(renderer,group.label,boundary_spec)
        if tw>right-x-24: raise ValueError('Group label does not fit')
        boundary_ink.append(styled_text(x+12,y+10,group.label,paint.foreground,boundary_spec));label_boxes.append((x+7,y+5,tw+10,max(24,boundary_spec['size']*boundary_spec['line_height'])))
    if dotted and frames:
        from .diagram_boundaries import region_decorations
        decoration,region_labels=region_decorations(diagram,layout,frames,boxes,group_boxes,width,height)
        boundaries.extend(decoration);label_boxes.extend(region_labels)
    obstacles=[]
    for name,box in boxes.items():
        x,y,w,h=box
        if x<24 or y<60 or x+w>width-24 or y+h>height-30: raise ValueError(f'Node {name} does not fit at readable size')
        if any(intersects(box,other,24) for other in obstacles): raise ValueError('Typed nodes overlap or lack clearance')
        if any(intersects(box,other,8) for other in label_boxes): raise ValueError('Boundary label overlaps node')
        obstacles.append(box)
    for x,y,w,h in label_boxes:
        if x<8 or y<50 or x+w>width-8 or y+h>height-8: raise ValueError('Boundary label exceeds diagram bounds')
    routes=[];used=[];captions=[];caption_boxes=[]
    inflated=[(x-22,y-22,w+44,h+44) for x,y,w,h in obstacles]+list(label_boxes)
    kinds={n.id:n.shape or n.kind for n in diagram.nodes}
    from .edge_labels import caption
    for edge in diagram.edges:
        source=boxes[edge.source];target=boxes[edge.target]
        dx=target[0]+target[2]/2-source[0]-source[2]/2
        dy=target[1]+target[3]/2-source[1]-source[3]/2
        preferred=(1 if dx>=0 else -1,0) if abs(dx)>=abs(dy) else (0,1 if dy>=0 else -1)
        sides=(preferred,*[v for v in ((1,0),(-1,0),(0,1),(0,-1)) if v!=preferred])
        pairs=[(v,(-v[0],-v[1])) for v in sides]
        pairs += [(u,v) for u in sides for v in sides if (u,v) not in pairs]
        text=edge.label or (edge.relation if diagram.show_relation_labels else '')
        failure=None
        for outgoing,incoming in pairs:
            def anchor(box,normal,kind):
                x,y,w,h=box;nx,ny=normal
                point=(x+w/2+nx*w/2,y+h/2+ny*h/2)
                if nx and kind=='input':point=(point[0]-9*nx,point[1])
                return point
            a=anchor(source,outgoing,kinds[edge.source]);b=anchor(target,incoming,kinds[edge.target])
            start=tuple(a[k]+36*outgoing[k] for k in (0,1))
            end=tuple(b[k]+36*incoming[k] for k in (0,1))
            occupied=obstacles+list(label_boxes)+caption_boxes
            if any(not (8<=p[0]<=width-8 and 8<=p[1]<=height-8) for p in (start,end)):continue
            # Anchors on slanted input bodies lie inside their enclosing rectangle.
            # Outward leads may leave their own enclosure, but no other obstacle.
            if not clear_segment(a,start,[o for o in occupied if o!=source]) or not clear_segment(end,b,[o for o in occupied if o!=target]):continue
            try:
                middle=route(start,end,inflated,width,height,used)
                compact=[]
                for point in (a,*middle,b):
                    if compact and point==compact[-1]:continue
                    if len(compact)>1 and (compact[-2][0]==compact[-1][0]==point[0] or compact[-2][1]==compact[-1][1]==point[1]):compact.pop()
                    compact.append(point)
                points=tuple(compact);curve=BezierRoute(points,12)
                if any(x<px<x+w and y<py<y+h for px,py in curve.samples[1:-1] for x,y,w,h in occupied):
                    raise ValueError('Rounded route crosses a node or label')
                planned=caption(renderer,text,points,occupied,(*routes,points),width,height,paint.foreground,spec=(paint.typography or {}).get('caption'),background=paint.label_background) if text else None
            except ValueError as exc:
                failure=exc;continue
            break
        else:
            raise ValueError(f'Edge {edge.source} -> {edge.target} cannot fit a clear route and label: {failure or "terminal leads obstructed"}; enlarge or reposition nodes')
        if planned:
            item,box=planned;captions.append(item);caption_boxes.append(box)
            # Future connectors must reserve the actual shaped caption ink.
            x,y,w,h=box;inflated.append((x-14,y-14,w+28,h+28))
        used.extend(zip(points,points[1:]));routes.append(points)
    result=(boxes,tuple(routes),tuple(boundaries+boundary_ink),tuple(label_boxes))
    return (*result,tuple(captions)) if with_labels else result


def relationship_geometry(points,relation,paint):
    ink=paint.edge_colour or paint.foreground;size=12
    a,b=points[0],points[-1]
    def direction(p,q):
        length=math.dist(p,q);return ((q[0]-p[0])/length,(q[1]-p[1])/length)
    u=direction(points[-2],b);v=direction(a,points[1]);items=[]
    start=a;end=b
    if relation in ('inheritance','implementation'):
        end=(b[0]-size*u[0],b[1]-size*u[1])
        corners=((end[0]-6*u[1],end[1]+6*u[0]),b,(end[0]+6*u[1],end[1]-6*u[0]))
        items.append(Polyline(corners,ink,paint.edge_width,closed=True))
    elif relation=='composition':
        start=(a[0]+20*v[0],a[1]+20*v[1])
        points_d=(a,(a[0]+10*v[0]-5*v[1],a[1]+10*v[1]+5*v[0]),start,(a[0]+10*v[0]+5*v[1],a[1]+10*v[1]-5*v[0]))
        items.append(Polyline(points_d,ink,paint.edge_width,ink,True))
    elif relation!='association':
        items.append(Polyline(((b[0]-size*u[0]-5*u[1],b[1]-size*u[1]+5*u[0]),b,(b[0]-size*u[0]+5*u[1],b[1]-size*u[1]-5*u[0])),ink,paint.edge_width))
    curve=BezierRoute((start,*points[1:-1],end),12)
    if relation in ('implementation','dependency','observation','binding'):
        items+=styled_line(curve.samples,ConnectionStyle.MUSIC if relation!='binding' else ConnectionStyle.CONTROL,ink,paint.background,paint.line_scale)
    else: items.append(Path(curve.commands(curve.pieces),stroke=ink,width=paint.edge_width))
    return tuple(items)


def build_typed(diagram,layout,width,height):
    boxes,routes,boundaries,label_boxes,captions=plan_typed(diagram,layout,width,height,with_labels=True)
    paint=layout.skin.schematic_style();items=[Rectangle(0,0,width,height,paint.background),Text(24,16,diagram.title,paint.foreground,**title_font(paint)),*boundaries]
    for edge,points in zip(diagram.edges,routes): items.extend(relationship_geometry(points,edge.relation,paint))
    for node in diagram.nodes: items.append(node_items(node,boxes[node.id],paint))
    items.extend(captions)
    return Scene(width,height,tuple(items))
