"""Renderer-independent chart inputs. None represents an absent observation."""
from dataclasses import dataclass
from enum import Enum
import math


class ChartKind(str, Enum):
    BAR = 'bar'
    LINE = 'line'
    AREA = 'area'
    SCATTER = 'scatter'


class BarMode(str, Enum):
    GROUPED = 'grouped'
    STACKED = 'stacked'
    SHARE = 'share'


@dataclass(frozen=True)
class Series:
    name: str
    values: tuple[float | None, ...]

    def __post_init__(self):
        object.__setattr__(self, 'values', tuple(self.values))


@dataclass(frozen=True)
class Chart:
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

    def __post_init__(self):
        object.__setattr__(self, 'categories', tuple(self.categories))
        object.__setattr__(self, 'series', tuple(self.series))
        object.__setattr__(self, 'kind', ChartKind(self.kind))
        object.__setattr__(self, 'bar_mode', BarMode(self.bar_mode))
        if self.x_values is not None:
            object.__setattr__(self, 'x_values', tuple(self.x_values))
        if not self.categories or not self.series:
            raise ValueError('Provide categories and at least one series')
        if any(not isinstance(c, str) or not c for c in self.categories):
            raise ValueError('Category labels must be nonempty strings')
        if len(set(self.categories)) != len(self.categories):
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
        if len(self.categories) > 1000 or len(self.series) > 24:
            raise ValueError('Use at most 1000 categories and 24 series')
        for s in self.series:
            if len(s.values) != len(self.categories):
                raise ValueError('Each series needs one value per category')
            for v in s.values:
                if v is not None:
                    finite_number(v)
        if not any(v is not None for s in self.series for v in s.values):
            raise ValueError('Provide at least one numeric observation')
        if self.kind != ChartKind.BAR and self.bar_mode != BarMode.GROUPED:
            raise ValueError('Stacked and share modes currently apply only to bars')
        if self.x_values is not None:
            if self.kind == ChartKind.BAR or len(self.x_values) != len(self.categories):
                raise ValueError('Numeric X values require a non-bar chart and matching length')
            for x in self.x_values:
                finite_number(x)
            if self.kind != ChartKind.SCATTER and any(a >= b for a, b in zip(self.x_values, self.x_values[1:])):
                raise ValueError('Line and area X values must be strictly increasing')


def finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('Observations must be finite numbers or None')
    try:
        valid = math.isfinite(value)
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError('Observations must be finite numbers')
