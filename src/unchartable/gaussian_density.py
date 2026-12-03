"""Displayed-axis Gaussian density with independent highlight selection."""
from dataclasses import dataclass, replace
import math
import struct
import zlib
from .chart_axes import Scale, Axis, coordinate
from .chart_model import Chart, Series, finite_number
from .scene import Image, Circle, Group
from .figure_annotations import FigureAnnotation


def gaussian_grid(points, bandwidth=.08, grid_size=(160,120)):
    """Return row-major peak-normalised density at cell centres in unit space.

    Input points are displayed-axis fractions, with Y increasing downwards.
    Bandwidth is a fraction of each axis; the bounded neighbourhood spans about
    three bandwidths. Limits: 1–5000 points, bandwidth .02–.18, grid up to 160×120.
    This is relative density, not a probability density or count histogram.

    >>> from unchartable import gaussian_grid
    >>> max(gaussian_grid(((.5,.5),), grid_size=(8,8)))
    1.0
    """
    finite_number(bandwidth)
    if not .02<=bandwidth<=.18: raise ValueError('Bandwidth must be .02–.18 of each displayed axis')
    if len(grid_size)!=2 or any(type(v) is not int or v<2 for v in grid_size) or grid_size[0]>160 or grid_size[1]>120: raise ValueError('Grid must be 2–160 by 2–120')
    points=tuple(points)
    if not 1<=len(points)<=5000: raise ValueError('Density needs 1–5000 observations')
    nx,ny=grid_size; grid=[0.]*(nx*ny); reach=3*bandwidth
    for x,y in points:
        finite_number(x);finite_number(y)
        for j in range(max(0,math.floor((y-reach)*ny)),min(ny-1,math.ceil((y+reach)*ny))+1):
            dy=((j+.5)/ny-y)/bandwidth
            for i in range(max(0,math.floor((x-reach)*nx)),min(nx-1,math.ceil((x+reach)*nx))+1):
                dx=((i+.5)/nx-x)/bandwidth
                grid[j*nx+i]+=math.exp(-.5*(dx*dx+dy*dy))
    peak=max(grid)
    return tuple(v/peak if peak else 0. for v in grid)


def grid_png(grid, shape, colour):
    nx,ny=shape;rgb=tuple(int(colour[i:i+2],16) for i in (1,3,5))
    rows=[]
    for j in range(ny):
        row=bytearray((0,))
        for v in grid[j*nx:(j+1)*nx]: row.extend((*rgb,round(v*255)))
        rows.append(bytes(row))
    def chunk(kind,data): return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',nx,ny,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b'')


@dataclass(frozen=True)
class GaussianScatter:
    """Relative density, circles or both, with independently highlighted groups.

    x/y are complete finite observations (1–5000). Scales transform data before
    smoothing, including log/reversed axes. mode is density/circles/both.
    sizes, if supplied, encode circle area relative to the dataset maximum.
    groups map observations to labels; highlighted selects up to six existing
    labels without changing density inputs or size normalisation. grid_size is
    bounded by 160×120. Output includes definitions, keys and group legends.

    >>> from unchartable import GaussianScatter, render
    >>> plot = GaussianScatter((1,2,3), (2,1,4), mode='both')
    >>> render(plot).media_type
    'image/svg+xml'
    """
    x: tuple
    y: tuple
    mode: str = 'both'
    bandwidth: float = .08
    x_scale: Scale = Scale()
    y_scale: Scale = Scale()
    sizes: tuple | None = None
    groups: tuple = ()
    highlighted: tuple = ()
    grid_size: tuple = (160,120)
    x_label: str = ''
    y_label: str = ''
    size_label: str = 'size'

    def __post_init__(self):
        object.__setattr__(self,'x',tuple(coordinate(v) for v in self.x));object.__setattr__(self,'y',tuple(coordinate(v) for v in self.y))
        object.__setattr__(self,'groups',tuple(self.groups));object.__setattr__(self,'highlighted',tuple(self.highlighted));object.__setattr__(self,'grid_size',tuple(self.grid_size))
        if self.mode not in ('density','circles','both') or not 1<=len(self.x)<=5000 or len(self.x)!=len(self.y): raise ValueError('Invalid scatter mode or observations')
        if self.groups and len(self.groups)!=len(self.x): raise ValueError('Groups must match observations')
        from .components import label
        for t in (*self.groups,*self.highlighted,self.x_label,self.y_label,self.size_label): label(t)
        if len(set(self.highlighted))!=len(self.highlighted) or len(self.highlighted)>6 or set(self.highlighted)-set(self.groups): raise ValueError('Choose up to six distinct existing groups')
        if self.sizes is not None:
            object.__setattr__(self,'sizes',tuple(self.sizes))
            if len(self.sizes)!=len(self.x): raise ValueError('Sizes must match observations')
            for v in self.sizes:
                finite_number(v)
                if v<0: raise ValueError('Sizes must be nonnegative')
        self.x_scale.resolve(self.x);self.y_scale.resolve(self.y)
        # Validate settings cheaply; the full grid is computed on demand.
        gaussian_grid(((.5,.5),),self.bandwidth,self.grid_size)

    @property
    def x_values(self):
        """Compatibility name for supplied X observations."""
        return self.x

    @property
    def displayed_points(self):
        xb=self.x_scale.resolve(self.x);yb=self.y_scale.resolve(self.y)
        return tuple((self.x_scale.fraction(x,xb),1-self.y_scale.fraction(y,yb)) for x,y in zip(self.x,self.y))

    def density_grid(self):
        """Numerical grid; independent of mode, sizes and highlighted groups."""
        return gaussian_grid(self.displayed_points,self.bandwidth,self.grid_size)

    @property
    def annotation_items(self):
        result=[]
        if self.mode!='circles':
            result += [FigureAnnotation(f'Relative Gaussian density; bandwidth {self.bandwidth:.0%} of each displayed axis; peak = 1'),FigureAnnotation('Relative density','scale',(0,1))]
        if self.sizes is not None:
            maximum=max(self.sizes)
            result.append(FigureAnnotation(f'Circle area: {self.size_label}; dataset maximum {maximum:g}'))
            if maximum: result.append(FigureAnnotation('Area key','bubble',(maximum/4,maximum)))
        result += [FigureAnnotation(group,'legend',palette_index=i+1) for i,group in enumerate(self.highlighted)]
        return tuple(result)

    def arrange_plot(self, context, width, height):
        xs=replace(self.x_scale,domain=self.x_scale.resolve(self.x));ys=replace(self.y_scale,domain=self.y_scale.resolve(self.y))
        chart=Chart(tuple(str(i) for i in range(len(self.x))), (Series('Observations',self.y),),kind='scatter',
                    x_values=self.x,width=int(width),height=int(height),x_axis=Axis(xs),y_axis=Axis(ys),x_label=self.x_label,y_label=self.y_label)
        base=context.charts.build(chart)
        # Explicit domains cause shared ChartLayout to wrap only data in its clip.
        data=base.items[-1];left,top,pw,ph=data.clip
        marks=[];palette=context.skin.chart_skin()
        if self.mode!='circles': marks.append(Image(left,top,pw,ph,grid_png(self.density_grid(),self.grid_size,palette.colors[0])))
        indices=sorted(range(len(self.x)),key=lambda i:(bool(self.groups and self.groups[i] in self.highlighted), -(self.sizes[i] if self.sizes else 1)))
        maximum=max(self.sizes) if self.sizes else 1
        points=self.displayed_points
        for i in indices:
            group=self.groups[i] if self.groups else ''
            selected=group in self.highlighted
            if self.mode=='density' and not selected: continue
            radius=18*math.sqrt(self.sizes[i]/maximum) if self.sizes is not None and maximum else 0 if self.sizes is not None else 5
            colour=palette.colors[(self.highlighted.index(group)+1)%len(palette.colors)] if selected else palette.colors[0]
            if self.highlighted and not selected:
                from .connection_palette import blend
                colour=blend(colour,palette.background,.55)
            x,y=points[i];marks.append(Circle(left+x*pw,top+y*ph,radius,colour))
        return (*base.items[:-1],Group(tuple(marks),clip=data.clip))

    def arrange(self, context, width, height):
        from .figure_annotations import AnnotatedFigure
        class Plot:
            def arrange(_, ctx, w, h): return self.arrange_plot(ctx,w,h)
        return AnnotatedFigure(Plot(),self.annotation_items).arrange(context,width,height)
