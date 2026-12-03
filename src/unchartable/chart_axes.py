"""Reusable numeric/date scales and axis policies, independent of rendering."""
from dataclasses import dataclass
from datetime import date, datetime, timezone
import math


def coordinate(value):
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.timestamp()
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day, tzinfo=timezone.utc).timestamp()
    from .chart_model import finite_number
    finite_number(value)
    return float(value)


@dataclass(frozen=True)
class Scale:
    """Numeric or UTC date coordinate transformation and domain policy.

    Parameters
    ----------
    kind : str, default 'linear'
        'linear', 'log' (base 10), or 'date'. Log observations must be positive.
    domain : (number | date | datetime, number | date | datetime) or None
        Explicit finite increasing bounds; None infers bounds from observations.
        Naive datetimes and dates are interpreted as UTC.
    reverse : bool, default False
        Reverse coordinate direction without changing the domain ordering.

    >>> from unchartable import Scale
    >>> Scale('log').fraction(10, (1, 100))
    0.5
    """
    kind: str = 'linear'
    domain: tuple | None = None
    reverse: bool = False

    def __post_init__(self):
        if self.kind not in ('linear', 'log', 'date'):
            raise ValueError('Scale kind must be linear, log or date')
        if type(self.reverse) is not bool:
            raise ValueError('Scale reverse must be boolean')
        if self.domain is not None:
            if len(self.domain) != 2:
                raise ValueError('Domain needs two endpoints')
            bounds = tuple(coordinate(v) for v in self.domain)
            if bounds[0] >= bounds[1] or not math.isfinite(bounds[1]-bounds[0]):
                raise ValueError('Domain must be finite and increasing')
            if self.kind == 'log' and bounds[0] <= 0:
                raise ValueError('Log domains must be positive')
            object.__setattr__(self, 'domain', bounds)

    def resolve(self, values, zero=False):
        values = tuple(coordinate(v) for v in values)
        if not values:
            raise ValueError('Scale needs observations')
        if self.kind == 'log' and any(v <= 0 for v in values):
            raise ValueError('Log observations must be positive')
        if self.domain is not None:
            return self.domain
        from .chart_layout import domain
        if self.kind == 'log':
            low, high = min(values), max(values)
            bounds = (low/10, high*10) if low == high else (low, high)
            if bounds[0] <= 0 or not all(math.isfinite(v) for v in bounds):
                raise ValueError('Log range is too extreme; supply an explicit domain')
            return bounds
        return domain(values, zero)

    def fraction(self, value, bounds):
        value = coordinate(value)
        low, high = bounds
        if self.kind == 'log':
            if value <= 0:
                raise ValueError('Log coordinates must be positive')
            low, high, value = math.log10(low), math.log10(high), math.log10(value)
        fraction = (value-low)/(high-low)
        return 1-fraction if self.reverse else fraction


@dataclass(frozen=True)
class Axis:
    """Axis scale, label, tick positions and text formatting.

    Parameters
    ----------
    scale : Scale
        Coordinate transform and optional explicit domain.
    label : str, default ''
        Single-line axis caption.
    ticks : sequence[number | date | datetime] or None
        1–100 explicit ticks; ticks outside the resolved domain are omitted.
        None generates ticks from the scale.
    format : str or None
        Python numeric format specification (for example '.1f') or strftime
        pattern for dates (for example '%b %d'). None chooses a default.

    label_wrap, label_angle, label_overflow
        Optional measured word-wrap width, rotation in degrees (-90..90), and
        error (default) or clip. These affect labels, never values or ordering.

    >>> from unchartable import Axis
    >>> Axis(ticks=(0, 1), format='.1f').tick_pairs((0, 1))
    ((0.0, '0.0'), (1.0, '1.0'))
    """
    scale: Scale = Scale()
    label: str = ''
    ticks: tuple | None = None
    format: str | None = None
    label_wrap: float | None = None
    label_angle: float = 0
    label_overflow: str = 'error'

    def __post_init__(self):
        def finite_number(value):
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):raise ValueError('Label geometry must be finite')
        finite_number(self.label_angle)
        if not -90<=self.label_angle<=90 or self.label_overflow not in ('error','clip'): raise ValueError('Invalid label angle or overflow policy')
        if self.label_wrap is not None:
            finite_number(self.label_wrap)
            if self.label_wrap<8: raise ValueError('Label wrap must be at least 8 units')
        if not isinstance(self.label, str) or any(ord(c) < 32 for c in self.label):
            raise ValueError('Axis label must be single-line text')
        if self.ticks is not None:
            object.__setattr__(self, 'ticks', tuple(coordinate(v) for v in self.ticks))
            if not self.ticks or len(self.ticks) > 100:
                raise ValueError('Provide 1–100 axis ticks')

    def tick_pairs(self, bounds):
        from .chart_layout import axis_ticks
        low, high = bounds
        if self.ticks is not None:
            values = [v for v in self.ticks if low <= v <= high]
        elif self.scale.kind == 'date':
            values = [low+(high-low)*i/2 for i in range(3)]
        elif self.scale.kind == 'log':
            values = [10.**i for i in range(math.ceil(math.log10(low)), math.floor(math.log10(high))+1)]
            if not values:
                values = [low, high]
        else:
            values, _ = axis_ticks(low, high)
        if self.scale.kind == 'date':
            default_format = '%Y-%m-%d' if high-low >= 172800 else '%m-%d %H:%M' if high-low >= 86400 else '%H:%M:%S'
            labels = [datetime.fromtimestamp(v, timezone.utc).strftime(self.format or default_format) for v in values]
        elif self.format:
            labels = [format(v, self.format) for v in values]
        elif self.ticks is None and self.scale.kind == 'linear':
            _, labels = axis_ticks(low, high)
        else:
            labels = [format(v, '.6g') for v in values]
        return tuple(zip(values, labels))


@dataclass(frozen=True)
class Annotation:
    """A single-line callout anchored to chart data coordinates.

    Parameters
    ----------
    x, y : number or date-like coordinate
        Data coordinates. For categorical X, use zero-based category indices.
    text : str
        Nonempty single-line caption.
    max_width : int, default 180
        Maximum callout text width in scene units, at least 20.

    >>> from unchartable import Annotation
    >>> Annotation(1, 18, 'Peak').text
    'Peak'
    """
    x: float
    y: float
    text: str
    max_width: int = 180

    def __post_init__(self):
        coordinate(self.x)
        coordinate(self.y)
        if not isinstance(self.text, str) or not self.text or any(ord(c) < 32 for c in self.text):
            raise ValueError('Annotation text must be a nonempty single-line string')
        if type(self.max_width) is not int or self.max_width < 20:
            raise ValueError('Annotation width must be at least 20')

    # Coordinates are data values; categorical x uses zero-based category indices.
