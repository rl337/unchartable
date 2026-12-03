"""Small supplied-observation components, with no signal analysis or resampling."""
from dataclasses import dataclass
from .chart_model import finite_number
from .scene import Rectangle, Polyline, Text


def bounds(value):
    value=tuple(value)
    if len(value)!=2: raise ValueError('Bounds require two endpoints')
    for v in value: finite_number(v)
    if value[1]<=value[0]: raise ValueError('Bounds must increase')
    return value


def observations(values):
    values=tuple(values)
    if not 1<=len(values)<=10000: raise ValueError('Provide 1–10000 observations')
    for v in values:
        if v is not None: finite_number(v)
    return values


def viewport(context,width,height,axes,unit,domain):
    if min(width,height)<8: raise ValueError('Compact viewport must be at least 8 by 8')
    left,bottom=(max(context.renderer.measure_text(f"{v:g}",10) for v in domain)+8,22) if axes else (1,1)
    top=8 if axes else 1
    if width-left<8 or height-bottom-top<8: raise ValueError('Axis labels need a larger viewport; disable axes')
    items=[]
    if axes:
        if context.renderer.measure_text(unit,10)>width-left: raise ValueError('Unit label does not fit')
        items=[Text(left,height-16,unit,context.skin.ink,10)]
    return left,top,width-1,height-bottom,items


@dataclass(frozen=True)
class CompactWaveform:
    """Render supplied min/max bins without inventing samples or clocks.

    edges has one more increasing position than minima/maxima. Both values of a
    missing bin are None; finite extrema must be ordered inside domain. axes is
    optional, with a supplied unit label. Fits small component viewports; use an
    explicit Figure for a 140-high report. No waveform aggregation is performed.

    >>> from unchartable import CompactWaveform, Figure, render
    >>> render(Figure(CompactWaveform((0,1,2),(-1,None),(1,None)),400,140,padding=0)).media_type
    'image/svg+xml'
    """
    edges: tuple
    minima: tuple
    maxima: tuple
    domain: tuple = (-1,1)
    axes: bool = False
    unit: str = 'Amplitude'

    def __post_init__(self):
        from .components import label
        label(self.unit)
        object.__setattr__(self,'edges',tuple(self.edges))
        object.__setattr__(self,'minima',observations(self.minima))
        object.__setattr__(self,'maxima',observations(self.maxima))
        object.__setattr__(self,'domain',bounds(self.domain))
        if type(self.axes) is not bool: raise ValueError('axes must be boolean')
        if len(self.edges)!=len(self.minima)+1 or len(self.maxima)!=len(self.minima): raise ValueError('Bin dimensions must match')
        for v in self.edges: finite_number(v)
        if any(b<=a for a,b in zip(self.edges,self.edges[1:])): raise ValueError('Edges must increase')
        for lo,hi in zip(self.minima,self.maxima):
            if lo is None and hi is None: continue
            if lo is None or hi is None or not self.domain[0]<=lo<=hi<=self.domain[1]: raise ValueError('Extrema must be ordered inside bounds; missing bins need two None values')

    def arrange(self,context,width,height):
        l,t,r,b,items=viewport(context,width,height,self.axes,self.unit,self.domain)
        sx=lambda v:l+(v-self.edges[0])/(self.edges[-1]-self.edges[0])*(r-l)
        sy=lambda v:b-(v-self.domain[0])/(self.domain[1]-self.domain[0])*(b-t)
        for i,(lo,hi) in enumerate(zip(self.minima,self.maxima)):
            if lo is None: continue
            x1,x2=sx(self.edges[i]),sx(self.edges[i+1])
            items.append(Rectangle(x1,sy(hi),x2-x1,max(.5,sy(lo)-sy(hi)),context.skin.accent,role='minmax-bin'))
        if self.axes:
            items.append(Polyline(((l,t),(l,b),(r,b)),context.skin.ink,1))
            for v in self.domain: items.append(Text(l-4,sy(v)-5,f'{v:g}',context.skin.ink,10,'end'))
        return tuple(items)


@dataclass(frozen=True)
class CompactSpectrum:
    """Render supplied spectral magnitudes at explicit positions in a small viewport.

    positions are increasing and lie in x_domain; values are finite inside
    domain or None. Missing observations break lines. No FFT or normalization
    is performed. axes adds a supplied unit label and endpoint values.

    >>> from unchartable import CompactSpectrum, Figure, render
    >>> render(Figure(CompactSpectrum((20,100,1000),(0.2,None,0.8),(20,1000)),400,140,padding=0)).media_type
    'image/svg+xml'
    """
    positions: tuple
    values: tuple
    x_domain: tuple
    domain: tuple = (0,1)
    axes: bool = False
    unit: str = 'Magnitude'

    def __post_init__(self):
        from .components import label
        label(self.unit)
        object.__setattr__(self,'positions',tuple(self.positions))
        object.__setattr__(self,'values',observations(self.values))
        for name in ('domain','x_domain'):object.__setattr__(self,name,bounds(getattr(self,name)))
        if type(self.axes) is not bool or len(self.positions)!=len(self.values):raise ValueError('Invalid axes or dimensions')
        for v in self.positions:finite_number(v)
        if any(b<=a for a,b in zip(self.positions,self.positions[1:])) or not all(self.x_domain[0]<=v<=self.x_domain[1] for v in self.positions):raise ValueError('Positions must increase inside x_domain')
        if any(v is not None and not self.domain[0]<=v<=self.domain[1] for v in self.values):raise ValueError('Magnitude outside domain')

    def arrange(self,context,width,height):
        l,t,r,b,items=viewport(context,width,height,self.axes,self.unit,self.domain)
        from .scene import Circle
        run=[]
        for x,v in [*zip(self.positions,self.values),(0,None)]:
            if v is not None:run.append((l+(x-self.x_domain[0])/(self.x_domain[1]-self.x_domain[0])*(r-l),b-(v-self.domain[0])/(self.domain[1]-self.domain[0])*(b-t)))
            else:
                if len(run)>1:items.append(Polyline(tuple(run),context.skin.accent,1))
                elif run:items.append(Circle(*run[0],.5,context.skin.accent))
                run=[]
        if self.axes:
            items.append(Polyline(((l,t),(l,b),(r,b)),context.skin.ink,1))
            for v in self.domain:items.append(Text(l-4,b-(v-self.domain[0])/(self.domain[1]-self.domain[0])*(b-t)-5,f'{v:g}',context.skin.ink,10,'end'))
        return tuple(items)


@dataclass(frozen=True)
class CompactMeter:
    """Segmented mono/stereo supplied levels with optional peaks and axes.

    values contains one or two finite dB levels or None. Bounds default to
    (-60,0); out-of-range levels clamp visually. segments defaults to 12 (2–64).
    With axes=False the component fits a 48×80 rectangle inside a larger Scene.
    Missing channels remain dark. This does not calculate levels or advance time.

    >>> from unchartable import CompactMeter, Figure, render
    >>> render(Figure(CompactMeter((-18,-9)),64,80,padding=0)).media_type
    'image/svg+xml'
    """
    values: tuple
    domain: tuple = (-60,0)
    peaks: tuple | None = None
    segments: int = 12
    axes: bool = False
    unit: str = 'dBFS'

    def __post_init__(self):
        from .components import label
        label(self.unit)
        object.__setattr__(self,'values',observations(self.values))
        object.__setattr__(self,'domain',bounds(self.domain))
        if len(self.values)>2 or type(self.axes) is not bool or type(self.segments) is not int or not 2<=self.segments<=64:raise ValueError('Use mono/stereo and 2–64 segments')
        if self.peaks is not None:
            object.__setattr__(self,'peaks',observations(self.peaks))
            if len(self.peaks)!=len(self.values):raise ValueError('Peaks must match channels')

    def arrange(self,context,width,height):
        l,t,r,b,items=viewport(context,width,height,self.axes,self.unit,self.domain)
        slot=(r-l)/len(self.values);step=(b-t)/self.segments
        if slot<4 or step<2:raise ValueError('Meter segments need a larger viewport or fewer segments')
        fraction=lambda v:max(0,min(1,(v-self.domain[0])/(self.domain[1]-self.domain[0])))
        for i,value in enumerate(self.values):
            for j in range(self.segments):
                lit=value is not None and (j+.5)/self.segments<=fraction(value)
                items.append(Rectangle(l+i*slot+1,b-(j+1)*step,slot-2,step-1,context.skin.accent if lit else context.skin.chart_skin().grid,role='meter-lit' if lit else 'meter-unlit'))
            if self.peaks and self.peaks[i] is not None:
                y=b-fraction(self.peaks[i])*(b-t)
                items.append(Polyline(((l+i*slot,y),(l+(i+1)*slot,y)),context.skin.ink,1))
        if self.axes:
            for v in self.domain:
                items.append(Text(l-4,b-fraction(v)*(b-t)-5,f'{v:g}',context.skin.ink,10,'end'))
        return tuple(items)
