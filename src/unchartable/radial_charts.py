"""Pie, doughnut and concentric dataset rings using cubic vector arcs."""
from dataclasses import dataclass
import math
from .chart_model import Series, finite_number
from .components import label
from .scene import Rectangle, Text, Path


def arc(cx, cy, radius, start, end):
    commands = []
    count = max(1, math.ceil(abs(end-start)/(math.pi/2)))
    for i in range(count):
        a, b = start+(end-start)*i/count, start+(end-start)*(i+1)/count
        k = 4/3*math.tan((b-a)/4)
        commands.append(('C', cx+radius*(math.cos(a)-k*math.sin(a)), cy+radius*(math.sin(a)+k*math.cos(a)),
                         cx+radius*(math.cos(b)+k*math.sin(b)), cy+radius*(math.sin(b)-k*math.cos(b)),
                         cx+radius*math.cos(b), cy+radius*math.sin(b)))
    return commands


@dataclass(frozen=True)
class RingChart:
    """Concentric rings comparing category proportions across datasets.

    Parameters
    ----------
    categories : sequence[str]
        Unique category labels, used consistently for segment colours and legend.
    series : sequence[Series]
        Datasets ordered outermost to innermost. Each has one finite nonnegative
        value per category and a finite positive total. Missing values are invalid.
    title : str, default ''
        Single-line heading.
    hole : float, default 0.45
        Fraction of radius left empty in the centre, from 0 inclusive to 0.9
        exclusive. Zero fills the innermost ring to its centre.

    Returns
    -------
    RingChart
        A Component accepted directly by render(), or placed inside Figure/Grid.

    Raises
    ------
    ValueError
        Invalid hole, duplicate labels, negative/missing values or zero total.
        Rendering rejects rings thinner than four units or labels that do not fit.


    Examples
    --------
    >>> from unchartable import RingChart, Series, render
    >>> chart = RingChart(('A', 'B'), (Series('Now', (3, 2)), Series('Before', (2, 3))), title='Share over time')
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    """
    categories: tuple[str, ...]
    series: tuple[Series, ...]
    title: str = ''
    hole: float = .45

    def __post_init__(self):
        object.__setattr__(self, 'categories', tuple(self.categories))
        object.__setattr__(self, 'series', tuple(self.series))
        finite_number(self.hole)
        if not 0 <= self.hole < .9 or not self.categories or not self.series:
            raise ValueError('Rings require data and a hole fraction from 0 to 0.9 exclusive')
        if len(set(self.categories)) != len(self.categories):
            raise ValueError('Radial categories must be unique')
        for text in (*self.categories, self.title, *(s.name for s in self.series)):
            label(text)
        for series in self.series:
            if len(series.values) != len(self.categories):
                raise ValueError('Ring values must match categories')
            for value in series.values:
                finite_number(value)
                if value < 0:
                    raise ValueError('Radial values must be nonnegative')
            total = sum(series.values)
            if not math.isfinite(total) or total <= 0:
                raise ValueError('Each radial dataset needs a finite positive total')

    def arrange(self, context, width, height):
        skin = context.skin.chart_skin()
        legend = max(context.renderer.measure_text(t, 14) for t in self.categories)+84
        cx, cy = (width-legend)/2, (height+36)/2
        radius = min(cx-24, (height-100)/2)
        if radius < 40 or 70+26*len(self.categories) > height or context.renderer.measure_text(self.title, 20) > width-32:
            raise ValueError('Radial chart viewport is too small')
        thickness = radius*(1-self.hole)/len(self.series)
        if thickness - (2 if len(self.series)>1 else 0) < 4:
            raise ValueError('Too many rings for this viewport')
        items = [Rectangle(0, 0, width, height, skin.background), Text(16, 16, self.title, skin.text, 20)]
        for j, series in enumerate(self.series):
            outer = radius-j*thickness
            inner = max(0, outer-thickness) + (2 if len(self.series)>1 and j < len(self.series)-1 else 0)
            start = -math.pi/2
            total = sum(series.values)
            for i, value in enumerate(series.values):
                end = start+value/total*2*math.pi
                if value:
                    commands = [('M', cx+outer*math.cos(start), cy+outer*math.sin(start)), *arc(cx, cy, outer, start, end)]
                    if inner > 0:
                        commands += [('L', cx+inner*math.cos(end), cy+inner*math.sin(end)), *arc(cx, cy, inner, end, start)]
                    else:
                        commands += [('L', cx, cy)]
                    commands.append(('Z',))
                    items.append(Path(tuple(commands), skin.colors[i % len(skin.colors)]))
                start = end
        for i, category in enumerate(self.categories):
            items.extend((Rectangle(width-legend+16, 70+i*26, 12, 12, skin.colors[i % len(skin.colors)]), Text(width-legend+36, 70+i*26, category, skin.text)))
        # Dataset ordering is explicit in the figure rather than implicit in ring colours.
        caption = ('Outer to inner: ' if len(self.series) > 1 else '') + ', '.join(s.name for s in self.series)
        if context.renderer.measure_text(caption, 14) > width-32:
            raise ValueError('Ring dataset caption does not fit')
        items.append(Text(16, height-22, caption, skin.text))
        return tuple(items)


def PieChart(categories, values, *, title='', name='Values'):
    """Create a filled pie showing parts of one whole.

    Parameters
    ----------
    categories : sequence[str]
        Unique labels, one per value, displayed in the legend.
    values : sequence[float]
        Finite nonnegative segment magnitudes with a positive total. Values need
        not add to 100; proportions are computed from their sum. None is invalid.
    title : str, keyword-only, default ''
        Single-line chart heading.
    name : str, keyword-only, default 'Values'
        Dataset caption below the chart.

    Returns
    -------
    RingChart
        A component configured with one dataset and a zero-size hole.
        Pass directly to render(), or wrap in Figure to control size/padding.

    Raises
    ------
    ValueError
        Mismatched label/value counts, invalid numbers or nonpositive total.


    Examples
    --------
    >>> from unchartable import PieChart, render
    >>> chart = PieChart(('North', 'South', 'West'), (4, 3, 2), title='Regional share')
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    """
    return RingChart(tuple(categories), (Series(name, tuple(values)),), title, 0)


def DoughnutChart(categories, values, *, title='', name='Values', hole=.45):
    """Create a single ring showing parts of one whole.

    Parameters
    ----------
    categories : sequence[str]
        Unique labels, one per value, displayed in the legend.
    values : sequence[float]
        Finite nonnegative segment magnitudes with a positive total. Values need
        not add to 100; proportions are computed from their sum. None is invalid.
    title : str, keyword-only, default ''
        Single-line chart heading.
    name : str, keyword-only, default 'Values'
        Dataset caption below the chart.
    hole : float, keyword-only, default 0.45
        Empty centre as a fraction of radius, in [0, 0.9).

    Returns
    -------
    RingChart
        A component configured with one dataset.
        Pass directly to render(), or wrap in Figure to control size/padding.

    Raises
    ------
    ValueError
        Mismatched label/value counts, invalid numbers or nonpositive total.


    Examples
    --------
    >>> from unchartable import DoughnutChart, render
    >>> chart = DoughnutChart(('North', 'South', 'West'), (4, 3, 2), title='Regional share')
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    """
    return RingChart(tuple(categories), (Series(name, tuple(values)),), title, hole)


@dataclass(frozen=True)
class CategoryShareRings:
    """One category per ring, each against the same positive dataset total.

    categories/values are nonempty equally sized sequences, with unique labels
    and finite nonnegative values. denominator defaults to sum(values); if given
    it must be positive and at least that sum. Outer-to-inner order is input order.
    hole is a radius fraction in [0,.9); rings thinner than four units fail.
    Muted remainder uses the skin grid colour. SVG/PNG consume the same arcs.

    >>> from unchartable import CategoryShareRings, render
    >>> rings = CategoryShareRings(('A','B','C'), (2,3,5))
    >>> rings.shares
    (0.2, 0.3, 0.5)
    >>> render(rings).media_type
    'image/svg+xml'
    """
    categories: tuple
    values: tuple
    title: str = ''
    hole: float = .35
    denominator: float | None = None

    def __post_init__(self):
        categories, values = tuple(self.categories), tuple(self.values)
        RingChart(categories, (Series('Values',values),), self.title, self.hole)
        total = sum(values) if self.denominator is None else self.denominator
        finite_number(total)
        if total <= 0 or total < sum(values): raise ValueError('Denominator must cover the positive dataset total')
        object.__setattr__(self,'categories',categories)
        object.__setattr__(self,'values',values)
        object.__setattr__(self,'denominator',total)

    @property
    def shares(self):
        return tuple(v/self.denominator for v in self.values)

    def arrange(self, context, width, height):
        skin=context.skin.chart_skin()
        labels=[f'{c}: {v:g} / {self.denominator:g} ({v/self.denominator:.1%})' for c,v in zip(self.categories,self.values)]
        legend=max(context.renderer.measure_text(t,14) for t in labels)+50
        cx=(width-legend)/2; cy=height/2+10; radius=min(cx-20,(height-100)/2)
        thickness=radius*(1-self.hole)/len(labels)
        if radius<40 or thickness-(2 if len(labels)>1 else 0)<4 or 80+26*len(labels)>height or context.renderer.measure_text(self.title,20)>width-32:
            raise ValueError('Category rings need more space; rings must be at least four units thick')
        items=[Rectangle(0,0,width,height,skin.background),Text(16,16,self.title,skin.text,20)]
        for i,share in enumerate(self.shares):
            outer=radius-i*thickness; inner=max(0,outer-thickness)+(2 if i<len(labels)-1 else 0)
            start=-math.pi/2; middle=start+share*math.tau
            for a,b,colour in ((start,middle,skin.colors[i%len(skin.colors)]),(middle,start+math.tau,skin.grid)):
                if b==a: continue
                commands=[('M',cx+outer*math.cos(a),cy+outer*math.sin(a)),*arc(cx,cy,outer,a,b)]
                if inner:
                    commands += [('L',cx+inner*math.cos(b),cy+inner*math.sin(b)),*arc(cx,cy,inner,b,a)]
                else: commands += [('L',cx,cy)]
                items.append(Path(tuple(commands+[('Z',)]),colour))
            items += [Rectangle(width-legend,50+26*i,12,12,skin.colors[i%len(skin.colors)]),Text(width-legend+20,48+26*i,labels[i],skin.text,14)]
        return tuple(items)
