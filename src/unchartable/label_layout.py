"""Ink-measured multiline rotated category labels."""
import math
from dataclasses import replace
from fontTools.pens.boundsPen import BoundsPen
from .scene import Text
from .text_geometry import draw_text
from .typography import font, measure


def label_lines(renderer,text,width,spec=None):
    spec=spec or dict(size=14,family="sans-serif",weight=400,style="normal",line_height=1.6)
    if width is None:return (text,)
    rows=[];line=''
    for word in text.split():
        if measure(renderer,word,spec)>width:raise ValueError('Category word exceeds label_wrap; increase wrap width')
        candidate=(line+' '+word).strip()
        if line and measure(renderer,candidate,spec)>width:rows.append(line);line=word
        else:line=candidate
    return tuple([*rows,line])


def measured_labels(renderer,lines,angle,ink,spec=None):
    """Translate rotated ink to a horizontally centred block with top at zero."""
    spec=spec or dict(size=14,family="sans-serif",weight=400,style="normal",line_height=1.6)
    a=math.radians(angle);c,s=math.cos(a),math.sin(a)
    font_path=getattr(getattr(renderer,'options',None),'font_path',None)
    runs=[renderer.text_layout.shape(t,**font(spec),font_path=font_path) for t in lines]
    leading=max(20,spec["size"]*spec["line_height"],max((r.line_height for r in runs),default=20),
                max((r.ink_bounds[3]-r.ink_bounds[1]+4 for r in runs if r.ink_bounds),default=0))
    items=[];bounds=[]
    for i,(text,run) in enumerate(zip(lines,runs)):
        y=i*leading
        item=Text(-y*s,y*c,text,ink,anchor='middle',angle=angle,**font(spec))
        pen=BoundsPen(None);draw_text(run,item,pen)
        if pen.bounds:bounds.append(pen.bounds)
        items.append(item)
    if not bounds:return tuple(items),(0,0)
    left=min(b[0] for b in bounds);top=min(b[1] for b in bounds)
    right=max(b[2] for b in bounds);bottom=max(b[3] for b in bounds)
    shift=(left+right)/2
    return tuple(replace(item,x=item.x-shift,y=item.y-top) for item in items),(right-left,bottom-top)


def label_extent(renderer,lines,angle,spec=None):
    return measured_labels(renderer,lines,angle,'#000000',spec)[1]


def label_items(lines,angle,ink,renderer,spec=None):
    return measured_labels(renderer,lines,angle,ink,spec)[0]
