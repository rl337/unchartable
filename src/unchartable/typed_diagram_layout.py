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


def intersects(a,b,pad=0):
    x,y,w,h=a;u,v,s,t=b
    return x<u+s+pad and u<x+w+pad and y<v+t+pad and v<y+h+pad


def rotated_label(renderer,text,x,y,angle,ink):
    run=renderer.text_layout.shape(text,14,font_path=getattr(getattr(renderer,'options',None),'font_path',None))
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


def measure(node,renderer):
    lines=(node.label,*node.fields,*node.methods,'scope: '+node.scope if node.scope else '', 'qualifier: '+node.qualifier if node.qualifier else '')
    width=max(150,math.ceil(max(renderer.measure_text(t,16 if i==0 else 13) for i,t in enumerate(lines))+36))
    software=node.kind in ('class','interface','provider')
    height=64+23*(len(node.fields)+len(node.methods))+ (23 if node.scope else 0)+(23 if node.qualifier else 0)
    if not software: height=70
    if (node.shape or node.kind)=='decision': width*=1.4;height=110
    return width,height


def node_items(node,box,paint):
    x,y,w,h=box;ink=paint.foreground;bg=paint.background
    appearance=node.shape or node.kind
    if appearance=='decision': points=((w/2,0),(w,h/2),(w/2,h),(0,h/2))
    elif appearance=='input': points=((18,0),(w,0),(w-18,h),(0,h))
    else: points=None
    if points: body=(Polyline(points,ink,1.5,bg,True),)
    else:
        radius=h/2 if appearance=='terminator' else 5
        body=(Rectangle(0,0,w,h,ink,radius=radius),Rectangle(1.5,1.5,w-3,h-3,bg,radius=max(0,radius-1.5)))
    if appearance=='subroutine': body=(*body,Polyline(((10,0),(10,h)),ink,1.5),Polyline(((w-10,0),(w-10,h)),ink,1.5))
    if node.kind in ('class','interface','provider'):
        stereotype=('abstract ' if node.abstract else '')+node.kind
        content=[Text(w/2,8,stereotype,ink,11,'middle'),Text(w/2,27,node.label,ink,16,'middle')]
        at=56
        for lines in (node.fields,node.methods):
            if lines:
                content.append(Polyline(((0,at-5),(w,at-5)),ink,1))
                for line in lines: content.append(Text(12,at,line,ink,13));at+=23
        for prefix,value in (('scope',node.scope),('qualifier',node.qualifier)):
            if value: content.append(Text(12,at,f'{prefix}: {value}',ink,13));at+=23
    else: content=[Text(w/2,h/2-9,node.label,ink,16,'middle')]
    return Group((*body,*content),x,y)


def plan_typed(diagram,layout,width,height):
    renderer=layout.renderer; sizes={n.id:measure(n,renderer) for n in diagram.nodes}
    positions={}; boundaries=[]; label_boxes=[]; boundary_ink=[]
    paint=layout.skin.schematic_style()
    if renderer.measure_text(diagram.title,22)>width-48: raise ValueError('Diagram title does not fit')
    if diagram.regions:
        n=len(diagram.regions)
        if diagram.region_layout=='paired':
            columns=min(2,n);rows=math.ceil(n/columns);cw=(width-48)/columns;ch=(height-104)/rows
            for i,region in enumerate(diagram.regions):
                x=24+(i%columns)*cw;y=64+(i//columns)*ch
                boundaries.append(Path((('M',x,y),('L',x+cw,y),('L',x+cw,y+ch),('L',x,y+ch),('Z',)),stroke=paint.border))
                text,box=rotated_label(renderer,region.label,x+cw/2,y+14,region.label_angle,paint.foreground)
                boundary_ink.append(text);label_boxes.append(box)
                cy=y+max(50,box[1]+box[3]-y+18)
                for identifier in region.nodes:
                    w,h=sizes[identifier];positions[identifier]=(x+(cw-w)/2,cy);cy+=h+48
                    if w>cw-48 or cy-48>y+ch-24: raise ValueError('Region members do not fit; enlarge figure')
        else:
            cx=width/2;cy=(height+40)/2;radius=min(width/2-30,(height-100)/2)
            for i,region in enumerate(diagram.regions):
                a=-math.pi/2+i*2*math.pi/n;b=a+2*math.pi/n;middle=(a+b)/2
                boundaries.append(Path((('M',cx,cy),('L',cx+radius*math.cos(a),cy+radius*math.sin(a)),*arc(cx,cy,radius,a,b),('Z',)),stroke=paint.border))
                lx=cx+.9*radius*math.cos(middle);ly=cy+.9*radius*math.sin(middle)
                text,box=rotated_label(renderer,region.label,lx,ly,region.label_angle,paint.foreground)
                boundary_ink.append(text);label_boxes.append(box)
                total=sum(sizes[name][1]+28 for name in region.nodes)-28
                at=cy+.53*radius*math.sin(middle)-total/2
                for name in region.nodes:
                    w,h=sizes[name];x=cx+.53*radius*math.cos(middle)-w/2;positions[name]=(x,at)
                    for px,py in ((x,at),(x+w,at),(x,at+h),(x+w,at+h)):
                        angle=(math.atan2(py-cy,px-cx)-a)%(2*math.pi)
                        if math.hypot(px-cx,py-cy)>radius-24 or angle>b-a: raise ValueError('Radial region cannot fit members; enlarge or use paired regions')
                    at+=h+28
    elif diagram.nodes[0].position is not None: positions={n.id:n.position for n in diagram.nodes}
    else:
        arcs=[(e.target,e.source) if e.relation in ('inheritance','implementation') else (e.source,e.target) for e in diagram.edges]
        pending={n.id for n in diagram.nodes};rank={}
        while pending:
            ready=[n.id for n in diagram.nodes if n.id in pending and all(a in rank for a,b in arcs if b==n.id)]
            if not ready: raise ValueError('Automatic hierarchy is cyclic; supply explicit positions')
            for name in ready:
                rank[name]=max((rank[a]+1 for a,b in arcs if b==name),default=0);pending.remove(name)
        x=56
        for column in range(max(rank.values())+1):
            names=[n.id for n in diagram.nodes if rank[n.id]==column];y=110
            for name in names: positions[name]=(x,y);y+=sizes[name][1]+layout.options.row_gap+32
            x+=max(sizes[name][0] for name in names)+max(150,layout.options.column_gap)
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
        boundaries.append(Path((('M',x,y),('L',right,y),('L',right,bottom),('L',x,bottom),('Z',)),stroke=paint.border))
        tw=renderer.measure_text(group.label,14)
        if tw>right-x-24: raise ValueError('Group label does not fit')
        boundary_ink.append(Text(x+12,y+10,group.label,paint.foreground,14));label_boxes.append((x+7,y+5,tw+10,24))
    obstacles=[]
    for name,box in boxes.items():
        x,y,w,h=box
        if x<24 or y<60 or x+w>width-24 or y+h>height-30: raise ValueError(f'Node {name} does not fit at readable size')
        if any(intersects(box,other,24) for other in obstacles): raise ValueError('Typed nodes overlap or lack clearance')
        if any(intersects(box,other,8) for other in label_boxes): raise ValueError('Boundary label overlaps node')
        obstacles.append(box)
    for x,y,w,h in label_boxes:
        if x<8 or y<50 or x+w>width-8 or y+h>height-8: raise ValueError('Boundary label exceeds diagram bounds')
    routes=[];used=[]
    inflated=[(x-22,y-22,w+44,h+44) for x,y,w,h in obstacles]+label_boxes
    for edge in diagram.edges:
        ax,ay,aw,ah=boxes[edge.source];bx,by,bw,bh=boxes[edge.target]
        dx=bx+bw/2-ax-aw/2;dy=by+bh/2-ay-ah/2
        if abs(dx)>=abs(dy):
            sign=1 if dx>=0 else -1
            a=(ax+aw if sign==1 else ax,ay+ah/2);b=(bx if sign==1 else bx+bw,by+bh/2);v=(sign,0)
        else:
            sign=1 if dy>=0 else -1
            a=(ax+aw/2,ay+ah if sign==1 else ay);b=(bx+bw/2,by if sign==1 else by+bh);v=(0,sign)
        kinds={n.id:n.shape or n.kind for n in diagram.nodes}
        if v[0] and kinds[edge.source]=='input': a=(a[0]-9*v[0],a[1])
        if v[0] and kinds[edge.target]=='input': b=(b[0]+9*v[0],b[1])
        start=tuple(a[k]+36*v[k] for k in (0,1));end=tuple(b[k]-36*v[k] for k in (0,1))
        middle=route(start,end,inflated,width,height,used)
        compact=[]
        for point in (a,*middle,b):
            if compact and point==compact[-1]: continue
            if len(compact)>1 and (compact[-2][0]==compact[-1][0]==point[0] or compact[-2][1]==compact[-1][1]==point[1]): compact.pop()
            compact.append(point)
        points=tuple(compact); curve=BezierRoute(points,12)
        # A rounded corner must remain outside uninflated boxes and label bounds.
        for px,py in curve.samples[1:-1]:
            if any(x<px<x+w and y<py<y+h for x,y,w,h in obstacles+label_boxes): raise ValueError('Smooth route violates obstacle clearance')
        used.extend(zip(points,points[1:]));routes.append(points)
    return boxes,tuple(routes),tuple(boundaries+boundary_ink),tuple(label_boxes)


def relationship_geometry(points,relation,paint):
    ink=paint.foreground;size=12
    a,b=points[0],points[-1]
    def direction(p,q):
        length=math.dist(p,q);return ((q[0]-p[0])/length,(q[1]-p[1])/length)
    u=direction(points[-2],b);v=direction(a,points[1]);items=[]
    start=a;end=b
    if relation in ('inheritance','implementation'):
        end=(b[0]-size*u[0],b[1]-size*u[1])
        corners=((end[0]-6*u[1],end[1]+6*u[0]),b,(end[0]+6*u[1],end[1]-6*u[0]))
        items.append(Polyline(corners,ink,1.8,closed=True))
    elif relation=='composition':
        start=(a[0]+20*v[0],a[1]+20*v[1])
        points_d=(a,(a[0]+10*v[0]-5*v[1],a[1]+10*v[1]+5*v[0]),start,(a[0]+10*v[0]+5*v[1],a[1]+10*v[1]-5*v[0]))
        items.append(Polyline(points_d,ink,1.8,ink,True))
    elif relation!='association':
        items.append(Polyline(((b[0]-size*u[0]-5*u[1],b[1]-size*u[1]+5*u[0]),b,(b[0]-size*u[0]+5*u[1],b[1]-size*u[1]-5*u[0])),ink,1.8))
    curve=BezierRoute((start,*points[1:-1],end),12)
    if relation in ('implementation','dependency','observation','binding'):
        items+=styled_line(curve.samples,ConnectionStyle.MUSIC if relation!='binding' else ConnectionStyle.CONTROL,ink,paint.background)
    else: items.append(Path(curve.commands(curve.pieces),stroke=ink,width=1.8))
    return tuple(items)


def build_typed(diagram,layout,width,height):
    boxes,routes,boundaries,label_boxes=plan_typed(diagram,layout,width,height)
    paint=layout.skin.schematic_style();items=[Rectangle(0,0,width,height,paint.background),Text(24,16,diagram.title,paint.foreground,22),*boundaries]
    for edge,points in zip(diagram.edges,routes): items.extend(relationship_geometry(points,edge.relation,paint))
    for node in diagram.nodes: items.append(node_items(node,boxes[node.id],paint))
    occupied=[*boxes.values(),*label_boxes]
    for edge,points in zip(diagram.edges,routes):
        caption=edge.label or edge.relation;tw=layout.renderer.measure_text(caption,12)
        for a,b in sorted(zip(points,points[1:]),key=lambda pair:-math.dist(*pair)):
            if a[1]==b[1] and abs(a[0]-b[0])>=tw+20:
                x=(a[0]+b[0]-tw)/2;y=a[1]-22;box=(x-4,y-4,tw+8,22)
                item=Text(x,y,caption,paint.foreground,12)
            elif a[0]==b[0] and abs(a[1]-b[1])>=tw+30:
                item,box=rotated_label(layout.renderer,caption,a[0]+24,(a[1]+b[1])/2,90,paint.foreground)
            else: continue
            if box[0]<8 or box[1]<50 or box[0]+box[2]>width-8 or box[1]+box[3]>height-8 or any(intersects(box,o,4) for o in occupied): continue
            if any(not clear_segment(c,d,(box,)) for other in routes for c,d in zip(other,other[1:])): continue
            items.append(item);occupied.append(box);break
        else: raise ValueError(f'Relationship label {caption!r} has no clear span; increase graph spacing')
    return Scene(width,height,tuple(items))
