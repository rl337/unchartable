"""Measured edge captions placed against all node, label and route obstacles."""
import math
from fontTools.pens.boundsPen import BoundsPen
from .scene import Text, Rectangle, Group
from .text_geometry import draw_text
from .graph_routing import clear_segment


def overlaps(a,b,pad=4):
    x,y,w,h=a;u,v,s,t=b
    return x<u+s+pad and u<x+w+pad and y<v+t+pad and v<y+h+pad


def caption(renderer,text,points,occupied,routes,width,height,ink,*,spec=None,background=None):
    from .skin_styles import readable
    if background:ink=readable(ink,background)
    spec=spec or dict(size=12,family='sans-serif',weight=400,style='normal')
    font={k:spec[k] for k in ('size','family','weight','style')}
    def label(x,y,value,colour,anchor,**kwargs):return Text(x,y,value,colour,anchor=anchor,**font,**kwargs)
    run=renderer.text_layout.shape(text,**font,font_path=getattr(getattr(renderer,'options',None),'font_path',None))
    tw=run.width
    for a,b in sorted(zip(points,points[1:]),key=lambda pair:-math.dist(*pair)):
        for fraction in (.5,.25,.75):
            mx=a[0]+fraction*(b[0]-a[0]);my=a[1]+fraction*(b[1]-a[1])
            candidates=[]
            if a[1]==b[1] and abs(a[0]-b[0])>=tw+12:
                candidates=[label(mx,my+offset,text,ink,'middle') for offset in (-22,10,-38,26)]
            elif a[0]==b[0]:
                candidates=[label(mx+offset,my,text,ink,'middle',angle=90) for offset in (24,-12,40,-28)] if abs(a[1]-b[1])>=tw+12 else []
                candidates += [label(mx+offset,my-7,text,ink,'start' if offset>0 else 'end') for offset in (12,-12,28,-28)]
            for item in candidates:
                pen=BoundsPen(None);draw_text(run,item,pen)
                l,t,r,bottom=pen.bounds or (item.x,item.y,item.x,item.y)
                box=(l-4,t-4,r-l+8,bottom-t+8)
                if l<8 or t<50 or r>width-8 or bottom>height-8:continue
                if any(overlaps(box,o) for o in occupied):continue
                if any(not clear_segment(c,d,(box,)) for route in routes for c,d in zip(route,route[1:])):continue
                return (Group((Rectangle(*box,background),item)) if background else item),box
    raise ValueError(f'Edge label {text!r} needs more clear space; increase row/column gaps or canvas extent')
