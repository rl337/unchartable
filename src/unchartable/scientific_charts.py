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
    low: str = '#f0f4ff'
    high: str = '#2751aa'
    domain: tuple[float, float] | None = None
    missing: str = '#dfe3ec'

    def __post_init__(self):
        from .scene import Skin
        Skin(colors=(self.low, self.high, self.missing))
        if self.domain is not None:
            Scale(domain=self.domain)
            object.__setattr__(self, 'domain', tuple(self.domain))

    def color(self, value, bounds):
        if value is None:
            return self.missing
        t = min(1, max(0, (value-bounds[0])/(bounds[1]-bounds[0])))
        rgb = [round(int(self.low[i:i+2], 16)*(1-t)+int(self.high[i:i+2], 16)*t) for i in (1, 3, 5)]
        return '#' + ''.join(f'{v:02x}' for v in rgb)


@dataclass(frozen=True)
class Heatmap:
    x_labels: tuple[str, ...]
    y_labels: tuple[str, ...]
    values: tuple[tuple[float | None, ...], ...]
    title: str = ''
    colors: ColorScale = ColorScale()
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
        left = max(context.renderer.measure_text(t, 14) for t in self.y_labels)+24
        top, bottom, right = 60, height-48, width-100
        cw, ch = (right-left)/len(self.x_labels), (bottom-top)/len(self.y_labels)
        if cw < 8 or ch < 8 or context.renderer.measure_text(self.title, 20) > width-32:
            raise ValueError('Heatmap viewport is too small')
        if any(context.renderer.measure_text(t, 14) > cw-4 for t in self.x_labels):
            raise ValueError('Heatmap column labels overlap')
        bounds = self.colors.domain or domain([v for row in self.values for v in row if v is not None])
        items = [Rectangle(0, 0, width, height, skin.chart_skin().background), Text(16, 16, self.title, skin.ink, 20)]
        for j, row in enumerate(self.values):
            items.append(Text(left-10, top+(j+.5)*ch-7, self.y_labels[j], skin.ink, anchor='end'))
            for i, value in enumerate(row):
                fill = self.colors.color(value, bounds)
                items.append(Rectangle(left+i*cw, top+j*ch, cw, ch, fill, 'heatmap-cell'))
                if self.show_values and value is not None:
                    caption = f'{value:.3g}'
                    if context.renderer.measure_text(caption, 14) > cw-4 or ch < 20:
                        raise ValueError('Heatmap values do not fit cells')
                    luminance = sum(int(fill[k:k+2], 16)*weight for k, weight in zip((1, 3, 5), (.2126, .7152, .0722)))
                    items.append(Text(left+(i+.5)*cw, top+(j+.5)*ch-7, caption, '#ffffff' if luminance < 140 else '#202638', anchor='middle'))
        for i, text in enumerate(self.x_labels):
            items.append(Text(left+(i+.5)*cw, bottom+12, text, skin.ink, anchor='middle'))
        for i in range(64):
            value = bounds[1]-(bounds[1]-bounds[0])*i/63
            items.append(Rectangle(right+20, top+i*(bottom-top)/64, 18, (bottom-top)/64+0.1, self.colors.color(value, bounds)))
        for value, yy in ((bounds[1], top), (bounds[0], bottom-14)):
            items.append(Text(right+44, yy, f'{value:.3g}', skin.ink))
        return tuple(items)


def waveform(samples, sample_rate, *, title='Waveform', max_points=800):
    """Preserve each time bucket's min/max in temporal order; no DSP dependency."""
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
    """Plot caller-supplied frequency/magnitude values; does not compute an FFT."""
    frequencies = tuple(frequencies)
    return Chart(tuple(str(i) for i in range(len(frequencies))), (Series('Magnitude', tuple(magnitudes)),),
                 kind=ChartKind.LINE, x_values=frequencies, title=title, x_label='Frequency (Hz)',
                 x_axis=Axis(Scale('log' if logarithmic else 'linear')))


def density(x, y, *, bins=(12, 8), title='Observation density'):
    """A 2D count histogram, not a kernel-density estimate. Maximum edge is inclusive."""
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
