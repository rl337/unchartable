"""Connection appearance rendered as shared vector scene primitives."""
from dataclasses import dataclass, replace
import math
from .directed_graph import ConnectionStyle
from .scene import Polyline, Circle, Path, Skin
from .connection_curves import BezierRoute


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


def outlined_line(items, color, width):
    """Outline the outer stroke, preserving dash gaps and recorded rail centres."""
    if color is None:
        return items
    # Recorded rails include a background stroke, which must remain on top.
    geometry=lambda item:item.commands if isinstance(item,Path) else item.points
    outer = items[:1] if len(items)==2 and geometry(items[0])==geometry(items[1]) else items
    return [*(replace(item,stroke=color,width=item.width+2*width) for item in outer), *items]


def curved_line(commands,points,style,color,background,scale):
    if style==ConnectionStyle.RECORDED:
        return [Path(commands,stroke=color,width=5*scale),Path(commands,stroke=background,width=1.6*scale)]
    if style in (ConnectionStyle.ELECTRICAL,ConnectionStyle.BUS):
        return [Path(commands,stroke=color,width=(3.5 if style==ConnectionStyle.BUS else 1.8)*scale)]
    return styled_line(points,style,color,background,scale)


class ConnectionSkin:
    """Default routed-line presentation with semantic patterns and arrowheads.

    Construct without arguments and return the instance from
    ChartConfig.get_connection_skin(). GraphEdge.style selects electrical, bus,
    acoustic, musical-event, control or recorded-value semantics. Skin geometry
    changes their appearance without changing graph connectivity.

    Extension methods: geometry(points, style, paint, terminal=True) returns scene
    primitives; clearance(paint) reserves routing space; node_overlay() supplies
    node-side artwork. port_inset() and terminal_lead() reserve endpoint geometry.
    The graph layout supplies route points and the widget's SchematicStyle.

    >>> from unchartable import ConnectionSkin
    >>> ConnectionSkin().port_inset()
    0
    """
    def port_inset(self):return 0
    def terminal_lead(self):return 0

    def node_overlay(self, points, style, paint):return ()

    def clearance(self, paint):
        return 18+2.5*paint.line_scale+(paint.edge_outline_width if paint.edge_outline else 0)+2

    def geometry(self, points, style, paint, *, terminal=True):
        curve=BezierRoute(points)
        commands=curve.commands(curve.pieces)
        points=tuple(curve.samples)
        outline=paint.edge_outline_width if paint.edge_outline else 0
        items=[Path(commands,stroke=paint.background,width=max(8,5*paint.line_scale+2*outline+3))]
        items.extend(outlined_line(curved_line(commands,points,style,paint.foreground,paint.background,paint.line_scale),paint.edge_outline,outline))
        if terminal:
            end,tangent=point_at(points,1)
            x,y=end;ux,uy=tangent;size=max(8,4*paint.edge_width)
            head=((x-size*ux-size/2*uy,y-size*uy+size/2*ux),end,
                  (x-size*ux+size/2*uy,y-size*uy-size/2*ux))
            items.extend(outlined_line([Polyline(head,paint.foreground,paint.edge_width)],paint.edge_outline,outline))
        return tuple(items)


def point_at(points, fraction):
    """Sample by travelled distance, ignoring repeated route vertices."""
    segments=[(a,b,math.dist(a,b)) for a,b in zip(points,points[1:]) if a!=b]
    if not segments:
        raise ValueError('Connection needs a nonzero route')
    remaining=sum(length for _,_,length in segments)*fraction
    for a,b,length in segments:
        if remaining<=length:
            u=((b[0]-a[0])/length,(b[1]-a[1])/length)
            return (a[0]+u[0]*remaining,a[1]+u[1]*remaining),u
        remaining-=length
    a,b,length=segments[-1]
    return b,((b[0]-a[0])/length,(b[1]-a[1])/length)


def split_route(points, fraction):
    total=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
    position,_=point_at(points,fraction)
    target=total*fraction;travelled=0;before=[points[0]]
    for i,(a,b) in enumerate(zip(points,points[1:])):
        length=math.dist(a,b)
        if travelled+length>=target:
            return tuple((*before,position)),tuple((position,*points[i+1:]))
        before.append(b);travelled+=length
    return tuple(points),(points[-1],points[-1])


@dataclass(frozen=True)
class FuseConnectionSkin(ConnectionSkin):
    """Render routed edges as a static burning fuse.

    Parameters
    ----------
    progress : float, default 0.58
        Finite burn position in [0, 1]. Change explicitly for separate animation
        frames; rendering does not advance time.
    cord, outline, burned, flame, core : str or None
        Optional six-digit hex colour overrides. None derives the token from the
        diagram's coordinated connection palette.

    Return an instance from ChartConfig.get_connection_skin(). GraphEdge.style
    still controls line semantics; the skin only changes visual treatment.
    Invalid progress or colours raise ValueError.

    >>> from unchartable import FuseConnectionSkin
    >>> FuseConnectionSkin(progress=.25).progress
    0.25
    """
    progress: float = .58
    cord: str | None = None
    outline: str | None = None
    burned: str | None = None
    flame: str | None = None
    core: str | None = None

    def __post_init__(self):
        if isinstance(self.progress,bool) or not isinstance(self.progress,(int,float)) or not math.isfinite(self.progress) or not 0<=self.progress<=1:
            raise ValueError('Fuse progress must be finite and between 0 and 1')
        Skin(colors=tuple(v for v in (self.cord,self.outline,self.burned,self.flame,self.core) if v is not None) or ('#000000',))

    def clearance(self, paint):
        return 44

    def geometry(self, points, style, paint, *, terminal=True):
        palette=paint.connection_palette
        self=replace(self,**{name:getattr(self,name) or getattr(palette,name) for name in ('cord','outline','burned','flame','core')})
        curve=BezierRoute(points)
        commands=curve.commands(curve.pieces)
        before_commands,after_commands=curve.split(self.progress)
        points=tuple(curve.samples)
        before,after=split_route(points,self.progress)
        scale=paint.edge_width/1.8
        items=[Path(commands,stroke=paint.background,width=12*scale)]
        for section,section_commands,color in ((before,before_commands,self.burned),(after,after_commands,self.cord)):
            items.extend(outlined_line(curved_line(section_commands,section,style,color,paint.background,scale*1.7),self.outline,1.2))
        total=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
        # A twisted cord texture on solid styles; patterned styles retain gaps.
        if style in (ConnectionStyle.ELECTRICAL,ConnectionStyle.BUS):
            for distance in range(8,int(total),12):
                if distance/total<=self.progress:continue
                (x,y),(ux,uy)=point_at(points,distance/total)
                items.append(Polyline(((x-2*ux-2*uy,y-2*uy+2*ux),
                                       (x+2*ux+2*uy,y+2*uy-2*ux)),self.outline,1))
        if terminal:
            (x,y),(ux,uy)=point_at(points,1)
            # Short metal socket, seated against the target node boundary.
            def local(a,b):return (x+a*ux-b*uy,y+a*uy+b*ux)
            socket=(local(-15,-7),local(-3,-9),local(0,-9),local(0,9),local(-3,9),local(-15,7))
            items.append(Polyline(socket,self.outline,2,fill=palette.metal,closed=True))
            items.append(Polyline((local(-11,-5),local(-11,5)),palette.highlight,2))
            items.append(Polyline((local(-4,-7),local(-4,7)),palette.outline,2))
        if terminal and self.progress<1:
            (x,y),_=point_at(points,self.progress)
            items.extend((Circle(x,y,8,palette.flame),
                Path((('M',x,y+5),('C',x-20,y-3,x-14,y-17,x-9,y-21),
                      ('Q',x-7,y-11,x-3,y-14),('Q',x+5,y-24,x+2,y-33),
                      ('C',x+24,y-16,x+19,y+1,x,y+5),('Z',)),self.flame,self.outline,1.5),
                Path((('M',x,y+3),('Q',x-9,y-5,x-2,y-15),('Q',x+1,y-6,x+7,y-11),
                      ('Q',x+12,y,x,y+3),('Z',)),self.core),
                Polyline(((x-19,y-24),(x-24,y-29)),self.flame,2),
                Polyline(((x+20,y-26),(x+24,y-32)),self.flame,2),
                Circle(x+1,y-40,2,self.core)))
        return tuple(items)


@dataclass(frozen=True)
class QuarterInchCableSkin(ConnectionSkin):
    """Render routed edges as quarter-inch cables with illustrated plugs.

    Parameters
    ----------
    cable, outline, highlight, metal, marker : str or None
        Six-digit hex colour overrides; None derives colours from the diagram's
        connection palette. Source/target markers help distinguish direction.
    source_plugged, target_plugged : bool, defaults True
        Hide the metal jack inside the socket when plugged in. False exposes the
        jack. This changes illustration only, not graph connectivity.

    Return an instance from ChartConfig.get_connection_skin(). Port inset and
    routing clearance account for plug handles and cable bends. Invalid colours
    or nonboolean plug states raise ValueError.

    >>> from unchartable import QuarterInchCableSkin
    >>> QuarterInchCableSkin(target_plugged=False).target_plugged
    False
    """
    cable: str | None = None
    outline: str | None = None
    highlight: str | None = None
    metal: str | None = None
    marker: str | None = None
    source_plugged: bool = True
    target_plugged: bool = True

    def __post_init__(self):
        Skin(colors=tuple(v for v in (self.cable,self.outline,self.highlight,self.metal,self.marker) if v is not None) or ('#000000',))
        if type(self.source_plugged) is not bool or type(self.target_plugged) is not bool:
            raise ValueError('Plug states must be boolean')

    def clearance(self, paint):
        return max(30,18+paint.edge_width*2)

    def terminal_lead(self):
        return 33+(25 if self.source_plugged and self.target_plugged else 35)

    def node_overlay(self, points, style, paint):
        palette=paint.connection_palette
        self=replace(self,**{name:getattr(self,name) or getattr(palette,name) for name in ('cable','outline','highlight','metal','marker')})
        samples=tuple(BezierRoute(points).samples)
        items=[]
        for source in (True,False):
            (x,y),(ux,uy)=point_at(samples,0 if source else 1)
            if not source:ux,uy=-ux,-uy
            plugged=self.source_plugged if source else self.target_plugged
            shift=10 if plugged else 0
            def local(a,b):return (x+(a-shift)*ux-b*uy,y+(a-shift)*uy+b*ux)
            def block(a,b,half,fill):
                return Polyline((local(a,-half),local(b,-half),local(b,half),local(a,half)),self.outline,1.2,fill=fill,closed=True)
            if not plugged:
                items.extend((block(0,10,3,self.metal),block(6,8,3.5,self.outline)))
            items.extend((block(10,27,6,self.metal),block(27,35,4,self.cable),
                          Polyline((local(12,-3),local(24,-3)),self.highlight,1.5)))
            for offset in (29,32):
                items.append(Polyline((local(offset,-4),local(offset,4)),self.outline,1))
        return tuple(items)

    def geometry(self, points, style, paint, *, terminal=True):
        palette=paint.connection_palette
        self=replace(self,**{name:getattr(self,name) or getattr(palette,name) for name in ('cable','outline','highlight','metal','marker')})
        curve=BezierRoute(points)
        commands=curve.commands(curve.pieces);samples=tuple(curve.samples)
        width=paint.edge_width*2
        items=[Path(commands,stroke=paint.background,width=width+7)]
        items.extend(outlined_line(curved_line(commands,samples,style,self.cable,paint.background,width/1.8),self.outline,1))
        if style in (ConnectionStyle.ELECTRICAL,ConnectionStyle.BUS):
            items.append(Path(commands,stroke=self.highlight,width=1.4))
        if not terminal:return tuple(items)
        # Fit decorations to short routes without reversing or overlapping them.
        size=min(1,curve.length/110)
        for source in (True,False):
            # Direction remains explicit even though both physical plugs match.
            fraction=44*size/curve.length
            (mx,my),(tx,ty)=point_at(samples,fraction if source else 1-fraction)
            def mark(a,b):return (mx+size*(a*tx-b*ty),my+size*(a*ty+b*tx))
            vertices=tuple(mark(a,b) for a,b in (((-4,-4),(4,-4),(4,4),(-4,4)) if source else ((-5,-5),(5,0),(-5,5))))
            items.append(Polyline(vertices,self.outline,1.3,fill=self.marker,closed=True,
                                  role='source-marker' if source else 'target-marker'))
        return tuple(items)
