"""Renderer-independent chart inputs. None represents an absent observation."""
from dataclasses import dataclass
from enum import Enum
import math
from .chart_axes import Axis, Annotation, coordinate


class ChartKind(str, Enum):
    """Geometry used by a Cartesian Chart or an individual Series.

    BAR compares categories; LINE connects observations; AREA fills below a trend;
    SCATTER plots independent points. String values are accepted by Chart/Series.

    >>> from unchartable import ChartKind
    >>> [kind.value for kind in ChartKind]
    ['bar', 'line', 'area', 'scatter']
    """
    BAR = 'bar'
    LINE = 'line'
    AREA = 'area'
    SCATTER = 'scatter'


class BarMode(str, Enum):
    """How bars or areas combine series at each observation.

    GROUPED places bars side by side (areas overlay); STACKED adds contributions;
    SHARE normalises contributions to percentages. LINE/SCATTER do not accept
    stacked or share modes. Use the enum or its lowercase string value.

    >>> from unchartable import BarMode
    >>> BarMode.SHARE.value
    'share'
    """
    GROUPED = 'grouped'
    STACKED = 'stacked'
    SHARE = 'share'


@dataclass(frozen=True)
class Series:
    """One named set of observations, optionally overriding chart geometry.

    Parameters
    ----------
    name : str
        Nonempty legend label, unique within the Chart.
    values : sequence[float | None]
        One finite number or missing value per category. None breaks line paths.
    kind : ChartKind or str or None
        Override the Chart kind for this series; None inherits it.
    sizes : sequence[float] or None
        Nonnegative bubble areas, one per observation; interpreted by scatter plots.
    marker_radius : float, default 3.5
        Nonnegative marker radius in scene units. Zero hides ordinary point markers.

    colors, color_labels : optional sequences
        One RGB/RGBA override (or None for skin default) per bar observation.
        Optional labels explain overrides in the legend; default uses categories.
        Missing grouped bars are omitted; stacked/share still require full rows.

    Raises
    ------
    ValueError
        Invalid marker radius, size values or length mismatch. Chart validates the
        observation values and category count when the series is attached.

    >>> from unchartable import Series
    >>> Series('Orders', (12, None, 18)).values
    (12, None, 18)
    """
    name: str
    values: tuple[float | None, ...]
    kind: ChartKind | None = None
    sizes: tuple[float, ...] | None = None
    marker_radius: float = 3.5
    colors: tuple[str | None,...] | None = None
    color_labels: tuple[str,...] | None = None

    def __post_init__(self):
        object.__setattr__(self, 'values', tuple(self.values))
        if self.colors is not None:
            from .paint import validate_paint
            object.__setattr__(self,'colors',tuple(self.colors))
            if len(self.colors)!=len(self.values):raise ValueError('Observation colours must match values')
            for color in self.colors:
                if color is not None:validate_paint(color)
        if self.color_labels is not None:
            from .components import label
            object.__setattr__(self,'color_labels',tuple(self.color_labels))
            if self.colors is None or len(self.color_labels)!=len(self.values):raise ValueError('Colour labels require matching colours')
            for text in self.color_labels:label(text)

        finite_number(self.marker_radius)
        if self.marker_radius < 0:
            raise ValueError('Marker radius must be nonnegative')
        if self.kind is not None:
            object.__setattr__(self, 'kind', ChartKind(self.kind))
        if self.sizes is not None:
            object.__setattr__(self, 'sizes', tuple(self.sizes))
            if len(self.sizes) != len(self.values):
                raise ValueError('Bubble sizes must match observations')
            for size in self.sizes:
                finite_number(size)
                if size < 0:
                    raise ValueError('Bubble areas must be nonnegative')


@dataclass(frozen=True)
class Chart:
    """A Cartesian chart containing labelled, immutable series.

    Parameters
    ----------
    categories : sequence[str]
        1–5000 nonempty observation labels (unique for categorical X). Every series must have one value
        per category. For numeric/date axes, labels still identify observations.
    series : sequence[Series]
        1–24 uniquely named series. At least one numeric value is required.
    kind : ChartKind or str, default 'bar'
        Default geometry: 'bar', 'line', 'area' or 'scatter'. Series.kind overrides
        it for mixed charts. Scatter supports numeric x_values and bubble sizes.
    bar_mode : BarMode or str, default 'grouped'
        'grouped', 'stacked' or 'share'; stacked/share apply to bars and areas.
        Share mode displays percentage contributions, not raw magnitudes.
    title, x_label, y_label : str
        Single-line captions; put units in the axis labels.
    x_values : sequence[number | date | datetime] or None
        Optional coordinate per category. Dates become UTC timestamps. None uses
        evenly spaced categories. Select Axis(Scale('date')) for date formatting.
    width, height : int, defaults 960, 540
        Canvas dimensions, each 320–4096. A ChartView replaces these with its
        allocated viewport rather than stretching the rendered image.
    x_axis, y_axis : Axis
        Scale, domain, ticks and formatting. Log scales require positive values.
    annotations : sequence[Annotation]
        Labels anchored to data coordinates; categorical X uses zero-based indices.

    Raises
    ------
    ValueError
        Invalid sizes, nonfinite data, mismatched lengths, duplicate names or
        unsupported geometry/mode combinations. Layout may also reject labels
        that cannot fit; increase the canvas or shorten the labels.

    Notes
    -----
    None marks a missing observation. Missing line values break the path rather
    than interpolate across the gap. Bars support zero and negative values.
    Data models do not select a renderer. render(chart) defaults to SVG.


    Examples
    --------
    >>> from unchartable import Chart, Series, render
    >>> chart = Chart(('Jan', 'Feb'), (Series('Orders', (12, 18)),), kind='bar', y_label='Orders')
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True

    All four Cartesian geometries use the same model:

    >>> from dataclasses import replace
    >>> [render(replace(chart, kind=kind)).media_type for kind in ('bar', 'line', 'area', 'scatter')]
    ['image/svg+xml', 'image/svg+xml', 'image/svg+xml', 'image/svg+xml']
    >>> [render(replace(chart, bar_mode=mode)).media_type for mode in ('stacked', 'share')]
    ['image/svg+xml', 'image/svg+xml']
    """
    categories: tuple[str, ...]
    series: tuple[Series, ...]
    kind: ChartKind = ChartKind.BAR
    bar_mode: BarMode = BarMode.GROUPED
    title: str = ''
    x_label: str = ''
    y_label: str = ''
    x_values: tuple[float, ...] | None = None
    width: int = 960
    height: int = 540
    x_axis: Axis = Axis()
    y_axis: Axis = Axis()
    annotations: tuple[Annotation, ...] = ()

    def __post_init__(self):
        object.__setattr__(self, 'categories', tuple(self.categories))
        object.__setattr__(self, 'series', tuple(self.series))
        object.__setattr__(self, 'kind', ChartKind(self.kind))
        object.__setattr__(self, 'bar_mode', BarMode(self.bar_mode))
        if self.x_values is not None:
            object.__setattr__(self, 'x_values', tuple(coordinate(x) for x in self.x_values))
        if not self.categories or not self.series:
            raise ValueError('Provide categories and at least one series')
        if any(not isinstance(c, str) or not c for c in self.categories):
            raise ValueError('Category labels must be nonempty strings')
        if self.x_values is None and len(set(self.categories)) != len(self.categories):
            raise ValueError('Category labels must be unique')
        if any(not isinstance(s.name, str) or not s.name for s in self.series):
            raise ValueError('Series names must be nonempty strings')
        if len({s.name for s in self.series}) != len(self.series):
            raise ValueError('Series names must be unique')
        if any(not isinstance(t, str) for t in (self.title, self.x_label, self.y_label)):
            raise ValueError('Chart captions must be strings')
        for text in (*self.categories, *(s.name for s in self.series), self.title, self.x_label, self.y_label):
            if any(ord(c) < 32 or 0x7f <= ord(c) < 0xa0 or 0xd800 <= ord(c) <= 0xdfff or ord(c) in (0xfffe, 0xffff) for c in text):
                raise ValueError('Labels must be single-line text without control characters or invalid Unicode')
        if any(type(n) is not int or not 320 <= n <= 4096 for n in (self.width, self.height)):
            raise ValueError('Canvas dimensions must be integers between 320 and 4096')
        if len(self.categories) > 5000 or len(self.series) > 24:
            raise ValueError('Use at most 5000 observations and 24 series')
        for s in self.series:
            if s.colors is not None and (s.kind or self.kind)!=ChartKind.BAR:raise ValueError('Observation colours apply to bar series')
            if len(s.values) != len(self.categories):
                raise ValueError('Each series needs one value per category')
            for v in s.values:
                if v is not None:
                    finite_number(v)
        if not any(v is not None for s in self.series for v in s.values):
            raise ValueError('Provide at least one numeric observation')
        if self.kind not in (ChartKind.BAR, ChartKind.AREA) and self.bar_mode != BarMode.GROUPED:
            raise ValueError('Stacked and share modes apply only to bars and areas')
        object.__setattr__(self, 'annotations', tuple(self.annotations))
        for annotation in self.annotations:
            coordinate(annotation.x)
            finite_number(annotation.y)
            if not isinstance(annotation.text, str) or not annotation.text:
                raise ValueError('Annotations need text')
        if self.y_axis.scale.kind in ('log', 'date') and any((s.kind or self.kind) in (ChartKind.BAR, ChartKind.AREA) for s in self.series):
            raise ValueError('Bars and areas require a linear Y scale for their zero baseline')
        if any(s.kind is not None for s in self.series) and self.bar_mode != BarMode.GROUPED:
            raise ValueError('Mixed layers require grouped mode')
        if self.x_values is None and (self.x_axis.scale.kind != 'linear' or self.x_axis.scale.domain is not None):
            raise ValueError('Configured X scales need explicit X coordinates')
        if self.kind == ChartKind.AREA and self.bar_mode != BarMode.GROUPED:
            if any(any(v is not None and v < 0 for v in s.values) and any(v is not None and v > 0 for v in s.values) for s in self.series):
                raise ValueError('Stacked area series must not change sign; split positive and negative series')
        if self.x_values is not None:
            if any((s.kind or self.kind) == ChartKind.BAR for s in self.series) or len(self.x_values) != len(self.categories):
                raise ValueError('Numeric X values require a non-bar chart and matching length')
            for x in self.x_values:
                finite_number(x)
            if any((s.kind or self.kind) != ChartKind.SCATTER for s in self.series) and any(a > b for a, b in zip(self.x_values, self.x_values[1:])):
                raise ValueError('Line and area X values must be nondecreasing')


def finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('Observations must be finite numbers or None')
    try:
        valid = math.isfinite(value)
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError('Observations must be finite numbers')
