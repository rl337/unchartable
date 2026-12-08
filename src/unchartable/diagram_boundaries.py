"""Renderer-neutral dotted boundaries and owner-side region labels."""
import math
from .scene import Circle


def dotted_line(a,b,color,width=1.8):
    length=math.dist(a,b);steps=max(1,math.ceil(length/max(4,width*3)))
    return tuple(Circle(a[0]+(b[0]-a[0])*i/steps,a[1]+(b[1]-a[1])*i/steps,width/2,color) for i in range(steps+1))


def dotted_box(box,color,width):
    x,y,w,h=box;corners=((x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y))
    return tuple(item for a,b in zip(corners,corners[1:]) for item in dotted_line(a,b,color,width))


def region_decorations(diagram,layout,frames,boxes,group_boxes,width,height):
    from .typed_diagram_layout import rotated_label,intersects
    from .typography import role_spec
    from .skin_styles import readable
    paint=layout.skin.schematic_style();styles=getattr(layout.skin,'resolved_styles',None);palette=styles['palette']['regions'] if styles else layout.skin.chart_skin().colors
    colors=[palette[i%len(palette)] for i in range(len(frames))]
    items=[];references={i:[] for i in range(len(frames))}
    def add(a,b,owners):
        for owner,normal in owners:
            references[owner].append((a,b,normal))
            offset=tuple(6*v for v in normal)
            items.extend(dotted_line(tuple(a[k]+offset[k] for k in (0,1)),tuple(b[k]+offset[k] for k in (0,1)),colors[owner],paint.stroke_width))
    if frames[0]['kind']=='rect':
        for i,f in enumerate(frames):
            for j,g in enumerate(frames[:i]):
                lo=max(f['y'],g['y']);hi=min(f['y']+f['h'],g['y']+g['h'])
                if hi>lo and math.isclose(g['x']+g['w'],f['x']):add((f['x'],lo),(f['x'],hi),((j,(-1,0)),(i,(1,0))))
                lo=max(f['x'],g['x']);hi=min(f['x']+f['w'],g['x']+g['w'])
                if hi>lo and math.isclose(g['y']+g['h'],f['y']):add((lo,f['y']),(hi,f['y']),((j,(0,-1)),(i,(0,1))))
    else:
        for i,f in enumerate(frames):
            ux,uy=math.cos(f['a']),math.sin(f['a']);normal=(-uy,ux)
            a=(f['cx']+14*ux,f['cy']+14*uy);b=(f['cx']+f['r']*ux,f['cy']+f['r']*uy)
            add(a,b,(((i-1)%len(frames),tuple(-v for v in normal)),(i,normal)))
            # Each region's heading belongs to its leading radial boundary.
            references[i]=[(a,b,normal)]
    occupied=[*boxes.values(),*group_boxes];label_boxes=[]
    def inside(frame,box,item):
        x,y,w,h=box
        # Test rotated outline/control points, not the empty corners of its AABB.
        points=[(command[k],command[k+1]) for command in item.commands for k in range(1,len(command),2)]
        for px,py in points:
            if frame['kind']=='rect':
                if not(frame['x']+8<=px<=frame['x']+frame['w']-8 and frame['y']+8<=py<=frame['y']+frame['h']-8):return False
            else:
                angle=(math.atan2(py-frame['cy'],px-frame['cx'])-frame['a'])%(2*math.pi)
                if math.hypot(px-frame['cx'],py-frame['cy'])>frame['r']-8 or angle>frame['b']-frame['a']:return False
        return True
    for i,(region,frame) in enumerate(zip(diagram.regions,frames)):
        found=None
        for a,b,normal in references[i]:
            dx,dy=b[0]-a[0],b[1]-a[1]
            angle=math.degrees(math.atan2(dy,dx))
            if angle>90:angle-=180
            if math.isclose(abs(angle),90):angle=-90
            angle=region.label_angle or angle
            for fraction in (.5,.3,.7,.2,.8,.4,.6):
                for distance in (28,48,68,88):
                    x=a[0]+dx*fraction+normal[0]*distance;y=a[1]+dy*fraction+normal[1]*distance
                    text,box=rotated_label(layout.renderer,region.label,x,y,angle,readable(colors[i],paint.background),role_spec(layout.skin,'caption'))
                    if inside(frame,box,text) and not any(intersects(box,other,8) for other in occupied):
                        found=(text,box);break
                if found:break
            if found:break
        if found is None:raise ValueError(f'Region label {region.id} needs clear space beside its boundary; enlarge the figure')
        item,box=found;items.append(item);label_boxes.append(box);occupied.append(box)
    return tuple(items),tuple(label_boxes)
