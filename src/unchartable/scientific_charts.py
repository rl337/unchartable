"""Scientific chart components and input helpers; no signal processing runtime."""
from dataclasses import dataclass, replace
import math
from .chart_axes import Axis, Scale
from .chart_model import Chart, Series, ChartKind, BarMode, finite_number
from .chart_layout import bar_intervals
from .components import label
from .scene import Group, Rectangle, Text


@dataclass(frozen=True)
class PanelChart:
    """Vertically aligned Cartesian charts with optional shared axis domains.

    Parameters
    ----------
    charts : sequence[Chart]
        Nonempty sequence, displayed top to bottom. Each allocated chart viewport
        must be at least 320 units high; two panels generally need an 800-high Figure.
    share_x : bool, default True
        Share X domain. Categorical charts need identical category sequences;
        numeric/date charts need compatible scale policies and domains.
    share_y : bool, default False
        Share Y domain; raw values and percentage charts cannot share this axis.
    gap : int, default 16
        Nonnegative vertical space between panels.

    Raises
    ------
    ValueError
        Empty chart sequence, incompatible shared axes or insufficient panel space.

    Notes
    -----
    Tick and legend columns are measured together so plot regions align. Panels
    accept Chart objects, not radial charts; use Grid for mixed chart families.


    Examples
    --------
    >>> from unchartable import PanelChart, Chart, Series, render
    >>> chart = PanelChart((Chart(('A', 'B'), (Series('Count', (2, 4)),)), Chart(('A', 'B'), (Series('Trend', (3, 5)),), kind='line')))
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    """
    charts: tuple[Chart, ...]
    share_x: bool = True
    share_y: bool = False
    gap: int = 16

    def __post_init__(self):
        object.__setattr__(self, 'charts', tuple(self.charts))
        if not self.charts or type(self.gap) is not int or self.gap < 0:
            raise ValueError('Panels need charts and a nonnegative integer gap')

    def arrange(self, context, width, height):
        count = len(self.charts)
        h = (height-self.gap*(count-1))//count
        charts = [replace(c, width=width, height=h) for c in self.charts]
        for direction, shared in (('x', self.share_x), ('y', self.share_y)):
            if not shared:
                continue
            if direction == 'y' and len({c.bar_mode == BarMode.SHARE for c in charts}) > 1:
                raise ValueError('Cannot share percentage and raw-value Y axes')
            axes = [getattr(c, direction+'_axis') for c in charts]
            if any(a.scale != axes[0].scale for a in axes):
                raise ValueError('Shared axes need matching scale policies/domains')
            if direction == 'x' and charts[0].x_values is None:
                if any(c.x_values is not None or c.categories != charts[0].categories for c in charts):
                    raise ValueError('Shared category axes need identical categories')
                continue
            values = []
            zero = False
            for c in charts:
                if direction == 'x':
                    if c.x_values is None:
                        raise ValueError('Cannot share numeric and category X axes')
                    values.extend(c.x_values)
                elif c.bar_mode != BarMode.GROUPED:
                    values.extend(v for row in bar_intervals(c) for pair in row for v in pair)
                    zero = True
                else:
                    values.extend(v for s in c.series for v in s.values if v is not None)
                    zero |= any((s.kind or c.kind) in (ChartKind.AREA, ChartKind.BAR) for s in c.series)
            bounds = axes[0].scale.resolve(values, zero)
            charts = [replace(c, **{direction+'_axis': replace(a, scale=replace(a.scale, domain=bounds))}) for c, a in zip(charts, axes)]
        # Measure all tick and legend columns before arranging any plot.
        left, right = 64, 0
        for c in charts:
            values = [v for s in c.series for v in s.values if v is not None]
            if c.bar_mode != BarMode.GROUPED:
                values = [v for row in bar_intervals(c) for pair in row for v in pair]
            bounds = c.y_axis.scale.resolve(values, any((s.kind or c.kind) in (ChartKind.BAR, ChartKind.AREA) for s in c.series))
            for _, tick in c.y_axis.tick_pairs(bounds):
                left = max(left, context.renderer.measure_text(tick + ('%' if c.bar_mode == BarMode.SHARE else ''), 14)+24)
            right = max(right, max(context.renderer.measure_text(s.name, 14) for s in c.series)+68)
        return tuple(Group(context.charts.build(c, (left, right)).items, 0, i*(h+self.gap), (0, 0, width, h)) for i, c in enumerate(charts))


@dataclass(frozen=True)
class ColorScale:
    """Continuous linear or symmetric-log heatmap colour mapping.

    Parameters
    ----------
    low, high : str
        Six-digit hex colours at the low/high end of the numeric domain.
    domain : (float, float) or None
        Finite increasing bounds; None infers the range from observed cells.
    missing : str, default '#dfe3ec'
        Six-digit hex colour used for None. Values outside the domain are clamped.
    midpoint, neutral : optional number and RGB colour
        An explicit interior midpoint maps to the neutral colour. Each side uses
        half the colour range; omit midpoint to retain two-colour interpolation.
    transform, linear_threshold : str and positive number
        linear (default) or symlog: v/t inside |v|<=t, otherwise
        sign(v)*(1+log10(|v|/t)). Fixed domains are shared unchanged across panels.

    >>> from unchartable import ColorScale
    >>> ColorScale(low='#000000', high='#ffffff').color(0.5, (0, 1))
    '#808080'
    """
    low: str = '#f0f4ff'
    high: str = '#2751aa'
    domain: tuple[float, float] | None = None
    missing: str = '#dfe3ec'
    midpoint: float | None = None
    neutral: str = '#ffffff'
    transform: str = 'linear'
    linear_threshold: float = 1

    def __post_init__(self):
        from .scene import Skin
        Skin(colors=(self.low, self.high, self.missing, self.neutral))
        if self.transform not in ('linear','symlog'): raise ValueError('Unknown colour transform')
        finite_number(self.linear_threshold)
        if self.linear_threshold <= 0: raise ValueError('linear_threshold must be positive')
        if self.midpoint is not None: finite_number(self.midpoint)
        if self.domain is not None:
            Scale(domain=self.domain)
            object.__setattr__(self, 'domain', tuple(self.domain))

    def mapped(self,value):
        if self.transform=='linear': return value
        # Continuous signed transform with a linear core and log10 tails.
        threshold=self.linear_threshold
        return value/threshold if abs(value)<=threshold else math.copysign(1+math.log10(abs(value)/threshold),value)

    def fraction(self,value,bounds):
        lo,hi=map(self.mapped,bounds)
        if self.midpoint is None: return max(0,min(1,(self.mapped(value)-lo)/(hi-lo)))
        if not bounds[0]<self.midpoint<bounds[1]: raise ValueError('Midpoint must lie strictly inside colour bounds')
        mid=self.mapped(self.midpoint);v=self.mapped(value)
        return max(0,min(1,.5*(v-lo)/(mid-lo) if v<=mid else .5+.5*(v-mid)/(hi-mid)))

    def value_at(self,fraction,bounds):
        lo,hi=map(self.mapped,bounds)
        if self.midpoint is None: v=lo+fraction*(hi-lo)
        else:
            self.fraction(self.midpoint,bounds)
            mid=self.mapped(self.midpoint)
            v=lo+fraction*2*(mid-lo) if fraction<=.5 else mid+(fraction-.5)*2*(hi-mid)
        if self.transform=='linear': return v
        return v*self.linear_threshold if abs(v)<=1 else math.copysign(self.linear_threshold*10**(abs(v)-1),v)

    def color(self, value, bounds):
        if value is None: return self.missing
        finite_number(value)
        t=self.fraction(value,bounds)
        from .connection_palette import blend
        if self.midpoint is None:return blend(self.low,self.high,t)
        return blend(self.low,self.neutral,t*2) if t<=.5 else blend(self.neutral,self.high,t*2-1)


@dataclass(frozen=True)
class Heatmap:
    """A labelled matrix whose cell colours encode numeric values.

    Parameters
    ----------
    x_labels, y_labels : sequence[str]
        Column labels from left to right and row labels from top to bottom.
    values : sequence[sequence[float | None]]
        Rectangular row-major matrix of shape (len(y_labels), len(x_labels)).
        At least one finite value is required. None uses ColorScale.missing.
    title : str, default ''
        Heading above the matrix.
    colors : ColorScale
        Low/high colours, optional fixed numeric domain and missing-cell colour.
    show_values : bool, default False
        Draw numeric values inside cells. Layout rejects text that cannot fit.

    Raises
    ------
    ValueError
        Empty/mismatched matrix, nonfinite values or insufficient viewport space.

    Notes
    -----
    render(heatmap) uses a default Figure. Wrap in Figure for explicit dimensions.


    Examples
    --------
    >>> from unchartable import Heatmap, render
    >>> chart = Heatmap(('Low', 'High'), ('A', 'B'), ((1, 3), (2, None)), title='Band energy', show_values=True)
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    """
    x_labels: tuple[str, ...]
    y_labels: tuple[str, ...]
    values: tuple[tuple[float | None, ...], ...]
    title: str = ''
    colors: ColorScale | None = None
    show_values: bool = False

    def __post_init__(self):
        for name in ('x_labels', 'y_labels'):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        object.__setattr__(self, 'values', tuple(tuple(row) for row in self.values))
        if not self.x_labels or not self.y_labels or len(self.values) != len(self.y_labels) or any(len(row) != len(self.x_labels) for row in self.values):
            raise ValueError('Heatmap matrix must match its row and column labels')
        for text in (*self.x_labels, *self.y_labels, self.title):
            label(text)
        for row in self.values:
            for value in row:
                if value is not None:
                    finite_number(value)
        if not any(v is not None for row in self.values for v in row):
            raise ValueError('Heatmap needs at least one observation')

    def arrange(self, context, width, height):
        from .chart_layout import domain
        skin = context.skin
        from .typography import role_spec,measure,text as styled_text
        axis=role_spec(skin,'axis');heading=role_spec(skin,'title',20);legend=role_spec(skin,'legend');body=role_spec(skin,'body')
        axis_step=max(20,axis['size']*axis['line_height'])
        legend_step=max(20,legend['size']*legend['line_height'])
        left = max(measure(context.renderer,t,axis) for t in self.y_labels)+24
        top, bottom, right = max(60,24+heading['size']*heading['line_height']), height-max(48,axis_step+24), width-max(100,legend['size']*5+30)
        cw, ch = (right-left)/len(self.x_labels), (bottom-top)/len(self.y_labels)
        if cw < 8 or ch < 8 or measure(context.renderer,self.title,heading) > width-32:
            raise ValueError('Heatmap viewport is too small')
        if any(measure(context.renderer,t,axis) > cw-4 for t in self.x_labels):
            raise ValueError('Heatmap column labels overlap')
        scale=self.colors or ColorScale()
        styles=getattr(skin,'resolved_styles',None)
        def colour(value,bounds):
            if styles and self.colors is None:
                from .skin_styles import continuous_colour
                return continuous_colour(styles,value,*bounds)
            return scale.color(value,bounds)
        bounds = scale.domain or domain([v for row in self.values for v in row if v is not None])
        items = [Rectangle(0, 0, width, height, skin.chart_skin().background), styled_text(16,16,self.title,skin.ink,heading)]
        for j, row in enumerate(self.values):
            items.append(styled_text(left-10,top+(j+.5)*ch-axis['size']/2,self.y_labels[j],skin.ink,axis,anchor='end'))
            for i, value in enumerate(row):
                fill = colour(value,bounds)
                items.append(Rectangle(left+i*cw, top+j*ch, cw, ch, fill, 'heatmap-cell'))
                if self.show_values and value is not None:
                    caption = f'{value:.3g}'
                    if measure(context.renderer,caption,body) > cw-4 or ch < body['size']*body['line_height']:
                        raise ValueError('Heatmap values do not fit cells')
                    luminance = sum(int(fill[k:k+2], 16)*weight for k, weight in zip((1, 3, 5), (.2126, .7152, .0722)))
                    items.append(styled_text(left+(i+.5)*cw,top+(j+.5)*ch-body['size']/2,caption,'#ffffff' if luminance < 140 else '#202638',body,anchor='middle'))
        for i, text in enumerate(self.x_labels):
            items.append(styled_text(left+(i+.5)*cw,bottom+12,text,skin.ink,axis,anchor='middle'))
        for i in range(64):
            value = scale.value_at(1-i/63,bounds)
            items.append(Rectangle(right+20, top+i*(bottom-top)/64, 18, (bottom-top)/64+0.1, colour(value,bounds)))
        for value, yy in ((bounds[1], top), (bounds[0], bottom-14)):
            items.append(styled_text(right+44,yy,f'{value:.3g}',skin.ink,legend))
        if scale.midpoint is not None:
            yy=top+(1-scale.fraction(scale.midpoint,bounds))*(bottom-top)
            items.append(styled_text(right+44,yy-legend['size']/2,f'{scale.midpoint:g}',skin.ink,legend))
        return tuple(items)


def waveform(samples, sample_rate, *, title='Waveform', max_points=800):
    """Create a time-domain line chart with peak-preserving downsampling.

    Parameters
    ----------
    samples : iterable[float]
        Nonempty finite amplitude samples in temporal order, at a uniform rate.
    sample_rate : float
        Positive samples per second. Sample i is plotted at i / sample_rate seconds.
    title : str, keyword-only, default 'Waveform'
        Heading above the plot.
    max_points : int, keyword-only, default 800
        Output budget from 4 to 1000. Each time bucket contributes its minimum and
        maximum in temporal order; this preserves peaks, not every original sample.

    Returns
    -------
    Chart
        Line chart with numeric time coordinates and hidden point markers.

    Raises
    ------
    ValueError
        Empty/nonfinite samples, nonpositive rate or invalid output budget.


    Examples
    --------
    >>> from unchartable import waveform, render
    >>> chart = waveform((0, .5, 1, .5, 0, -.5, -1, 0), 8, title='One second of samples')
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    """
    samples = tuple(samples)
    finite_number(sample_rate)
    if sample_rate <= 0 or not samples or type(max_points) is not int or not 4 <= max_points <= 1000:
        raise ValueError('Waveform needs samples, positive rate and 4–1000 output points')
    for value in samples:
        finite_number(value)
    step = max(1, math.ceil(len(samples)/(max_points//2)))
    points = []
    for start in range(0, len(samples), step):
        ids = range(start, min(start+step, len(samples)))
        points.extend(sorted(set((min(ids, key=samples.__getitem__), max(ids, key=samples.__getitem__)))))
    return Chart(tuple(str(i) for i in points), (Series('Amplitude', tuple(samples[i] for i in points), marker_radius=0),), kind=ChartKind.LINE,
                 x_values=tuple(i/sample_rate for i in points), title=title, x_label='Time (s)', y_label='Amplitude')


def spectrum(frequencies, magnitudes, *, logarithmic=True, title='Spectrum'):
    """Create a frequency/magnitude line chart from supplied spectral data.

    Parameters
    ----------
    frequencies, magnitudes : iterable[float]
        Matching nonempty finite sequences. Supply frequencies in increasing order
        for a conventional connected spectrum; this helper does not sort them.
    logarithmic : bool, keyword-only, default True
        Use logarithmic X spacing; all frequencies must then be positive. False
        selects a linear frequency axis. Magnitudes remain on a linear Y axis.
    title : str, keyword-only, default 'Spectrum'
        Plot heading. X units are Hz; supply magnitudes in your chosen units.

    Returns
    -------
    Chart
        A line chart, not an FFT result. This function does no signal processing.

    Raises
    ------
    ValueError
        Mismatched lengths/nonfinite values; nonpositive log frequencies fail
        when the chart is laid out.


    Examples
    --------
    >>> from unchartable import spectrum, render
    >>> chart = spectrum((20, 100, 1000, 10000), (.2, 1, .4, .1))
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    """
    frequencies = tuple(frequencies)
    return Chart(tuple(str(i) for i in range(len(frequencies))), (Series('Magnitude', tuple(magnitudes)),),
                 kind=ChartKind.LINE, x_values=frequencies, title=title, x_label='Frequency (Hz)',
                 x_axis=Axis(Scale('log' if logarithmic else 'linear')))


def density(x, y, *, bins=(12, 8), title='Observation density'):
    """Count paired observations in a rectangular two-dimensional histogram.

    Parameters
    ----------
    x, y : iterable[float]
        Matching nonempty finite coordinate sequences. Each pair is one observation.
    bins : (int, int), keyword-only, default (12, 8)
        Number of X and Y bins, each from 1 to 100. Bins span the observed domain;
        the maximum edge is inclusive. Constant coordinates get an expanded domain.
    title : str, keyword-only, default 'Observation density'
        Heading above the matrix.

    Returns
    -------
    Heatmap
        Counts per bin, with high Y values at the top. This is a count histogram,
        not a Gaussian/kernel density estimate or a probability density.

    Raises
    ------
    ValueError
        Empty, unequal or nonfinite coordinates, or invalid bin counts.


    Examples
    --------
    >>> from unchartable import density, render
    >>> chart = density((0, 1, 1, 2), (0, 1, 2, 2), bins=(3, 3))
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    """
    from .chart_layout import domain
    x, y = tuple(x), tuple(y)
    if not x or len(x) != len(y) or len(bins) != 2 or any(type(b) is not int or not 1 <= b <= 100 for b in bins):
        raise ValueError('Density needs paired observations and 1–100 bins per axis')
    for v in (*x, *y):
        finite_number(v)
    xmin, xmax = domain(x); ymin, ymax = domain(y)
    nx, ny = bins
    counts = [[0]*nx for _ in range(ny)]
    for xx, yy in zip(x, y):
        i = min(nx-1, int((xx-xmin)/(xmax-xmin)*nx))
        j = min(ny-1, int((yy-ymin)/(ymax-ymin)*ny))
        counts[ny-1-j][i] += 1
    return Heatmap(tuple(f'{xmin+(i+.5)*(xmax-xmin)/nx:.3g}' for i in range(nx)),
                   tuple(f'{ymax-(j+.5)*(ymax-ymin)/ny:.3g}' for j in range(ny)), tuple(tuple(row) for row in counts), title)
