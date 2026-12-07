"""Signed polar response without changing samples or hiding missing intervals."""
from dataclasses import dataclass
import math


def signed_polar_paths(samples, maximum, *, units='degrees', origin=-90, clockwise=True):
    """Return normalized paths: radius abs(value)/maximum, sign kept separately.

    Angles are supplied explicitly; no wrap/closure or interpolation across None
    is invented. Sign crossings split at the origin. Positive paths are solid;
    negative paths must remain dashed regardless of skin defaults.
    """
    if not math.isfinite(maximum) or maximum<=0 or units not in ('degrees','radians') or not math.isfinite(origin) or type(clockwise) is not bool:raise ValueError('Invalid polar domain/orientation')
    values=[]
    for angle,value in samples:
        if not math.isfinite(angle) or value is not None and (not math.isfinite(value) or abs(value)>maximum):raise ValueError('Invalid signed polar sample')
        a=math.radians(origin)+(math.radians(angle) if units=='degrees' else angle)*(1 if clockwise else -1)
        values.append(None if value is None else (value,(abs(value)/maximum*math.cos(a),abs(value)/maximum*math.sin(a))))
    paths=[]; contiguous=False
    def segment(negative,a,b):
        nonlocal contiguous
        if contiguous and paths and paths[-1]['negative']==negative and paths[-1]['points'][-1]==a:paths[-1]['points'].append(b)
        else:paths.append(dict(negative=negative,points=[a,b]))
        contiguous=True
    for a,b in zip(values,values[1:]):
        if a is None or b is None:
            contiguous=False;continue
        if a[0]*b[0]<0:
            segment(a[0]<0,a[1],(0.,0.));segment(b[0]<0,(0.,0.),b[1])
        else:segment(a[0]<0 or b[0]<0,a[1],b[1])
    return paths


@dataclass(frozen=True)
class SignedPolar:
    """Static signed polar component with an explicit sign legend.

    Supply (angle, value-or-None) pairs and positive maximum radius. Rendering
    retains the declared domain, angles and missing intervals without DSP.
    """
    samples: tuple
    maximum: float=1
    units: str='degrees'
    origin: float=-90
    clockwise: bool=True

    def arrange(self,context,width,height):
        from .scene import Polyline,Text
        from .scientific_panels import _dashed
        if width<120 or height<120:raise ValueError('SignedPolar requires at least 120 x 120')
        paths=signed_polar_paths(self.samples,self.maximum,units=self.units,origin=self.origin,clockwise=self.clockwise)
        skin=context.skin.chart_skin();cx=width/2;cy=(height-30)/2;r=min(width-40,height-60)/2
        items=[]
        for f in (.5,1):
            points=tuple((cx+r*f*math.cos(i*math.pi/32),cy+r*f*math.sin(i*math.pi/32)) for i in range(65));items.append(Polyline(points,skin.grid,1))
        for p in paths:
            points=tuple((cx+x*r,cy+y*r) for x,y in p['points'])
            items.extend(_dashed(points,skin.colors[0]) if p['negative'] else (Polyline(points,skin.colors[0],2),))
        legend=f'+ solid / - dashed; radius 0..{self.maximum:g}'
        if context.renderer.measure_text(legend,12)>width-16:raise ValueError('Signed polar legend does not fit')
        items.append(Text(8,height-22,legend,skin.text,12))
        return tuple(items)
