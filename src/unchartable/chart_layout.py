"""Resolve values to shared drawing geometry before selecting an output format."""
import math
from .chart_model import Chart, ChartKind, BarMode
from .scene import Skin, Scene, Rectangle, Polyline, Circle, Text
from .renderers.base import Renderer


def domain(values, zero=False):
    low, high = min(values), max(values)
    if zero:
        low, high = min(low, 0), max(high, 0)
    if low == high:
        pad = abs(low) * .1 or 1
        low, high = low - pad, high + pad
    if not math.isfinite(high-low) or high <= low:
        raise ValueError('Numeric range is too extreme; rescale input units')
    return low, high


def axis_ticks(low, high):
    values = list(dict.fromkeys(low + (high-low)*(i/5) for i in range(6)))
    for precision in range(3, 18):
        labels = [format(v, f'.{precision}g') for v in values]
        if len(set(labels)) == len(values):
            return values, labels
    raise ValueError('Tick range cannot be represented distinctly; rescale input units')


def bar_intervals(chart):
    rows = []
    for i in range(len(chart.categories)):
        row = [s.values[i] for s in chart.series]
        if any(v is None for v in row):
            raise ValueError('Bar charts require complete observations')
        if chart.bar_mode == BarMode.SHARE:
            if any(v < 0 for v in row) or sum(row) <= 0:
                raise ValueError('Shares require nonnegative values and positive category totals')
            total = sum(row)
            if not math.isfinite(total):
                raise ValueError('Category total is too large')
            row = [v / total * 100 for v in row]
        positive = negative = 0
        intervals = []
        for value in row:
            start = 0 if chart.bar_mode == BarMode.GROUPED else positive if value >= 0 else negative
            end = start + value
            if not math.isfinite(end):
                raise ValueError('Stacked total is too large')
            if value >= 0:
                positive = end
            else:
                negative = end
            intervals.append((start, end))
        rows.append(intervals)
    return rows


class ChartLayout:
    def __init__(self, renderer: Renderer, skin: Skin):
        self.renderer = renderer
        self.skin = skin

    def build(self, chart: Chart) -> Scene:
        skin = self.skin
        items = [Rectangle(0, 0, chart.width, chart.height, skin.background)]
        intervals = bar_intervals(chart) if chart.kind == ChartKind.BAR else None
        values = [v for row in intervals for pair in row for v in pair] if intervals else [v for s in chart.series for v in s.values if v is not None]
        low, high = domain(values, chart.kind in (ChartKind.BAR, ChartKind.AREA))
        tick_values, tick_labels = axis_ticks(low, high)
        if chart.bar_mode == BarMode.SHARE:
            tick_labels = [label + '%' for label in tick_labels]
        left = max(64, max(self.renderer.measure_text(t, 14) for t in tick_labels) + 24)
        legend_width = max(self.renderer.measure_text(s.name, 14) for s in chart.series) + 40
        right = chart.width - legend_width - 28
        top, bottom = 86, chart.height - 76
        if right-left < 160 or 90+len(chart.series)*26 > bottom:
            raise ValueError('Labels or legend do not fit; use a larger canvas or shorter labels')
        for caption, size, available in ((chart.title, 20, chart.width-48), (chart.y_label, 14, right-left)):
            if self.renderer.measure_text(caption, size) > available:
                raise ValueError('Caption does not fit; increase width or shorten caption')
        if self.renderer.measure_text(chart.x_label, 14) > right-left:
            raise ValueError('X-axis label does not fit')
        items += [Text(24, 18, chart.title, skin.text, 20), Text(left, 56, chart.y_label, skin.text)]
        y = lambda v: bottom - (v-low)/(high-low)*(bottom-top)
        for value, label in zip(tick_values, tick_labels):
            yy = y(value)
            items += [Polyline(((left, yy), (right, yy)), skin.grid, 1), Text(left-10, yy-7, label, skin.text, anchor='end')]
        items.append(Polyline(((left, top), (left, bottom), (right, bottom)), skin.text, 1))
        if low <= 0 <= high:
            items.append(Polyline(((left, y(0)), (right, y(0))), skin.text, 1))
        n = len(chart.categories)
        if chart.x_values is not None:
            xmin, xmax = domain(chart.x_values)
            xs = [left+(x-xmin)/(xmax-xmin)*(right-left) for x in chart.x_values]
            xticks, xlabels = axis_ticks(xmin, xmax)
            axis_pairs = [(left+(x-xmin)/(xmax-xmin)*(right-left), label) for x, label in zip(xticks, xlabels)]
        else:
            xs = [left+(i+.5)*(right-left)/n for i in range(n)]
            axis_pairs = list(zip(xs, chart.categories))
        previous_end = -math.inf
        for xx, label in axis_pairs:
            half = self.renderer.measure_text(label, 14)/2
            if xx-half < previous_end+6 or xx-half < 0 or xx+half > chart.width:
                raise ValueError('X-axis labels overlap; use fewer categories or a wider canvas')
            previous_end = xx+half
            items.append(Text(xx, bottom+14, label, skin.text, anchor='middle'))
        items.append(Text((left+right)/2, chart.height-25, chart.x_label, skin.text, anchor='middle'))
        for si, series in enumerate(chart.series):
            color = skin.colors[si % len(skin.colors)]
            items += [Rectangle(right+24, top+si*26, 12, 12, color), Text(right+44, top+si*26, series.name, skin.text)]
            if intervals is not None:
                slot = (right-left)/n
                grouped = chart.bar_mode == BarMode.GROUPED
                width = slot*.8/(len(chart.series) if grouped else 1)
                for i, row in enumerate(intervals):
                    start, end = row[si]
                    xx = xs[i]-slot*.4+(si*width if grouped else 0)
                    items.append(Rectangle(xx, min(y(start), y(end)), width*.94 if grouped else width, abs(y(end)-y(start)), color, 'bar'))
                continue
            segments, current = [], []
            for xx, value in zip(xs, series.values):
                if value is None:
                    if current:
                        segments.append(current)
                        current = []
                else:
                    current.append((xx, y(value)))
            if current:
                segments.append(current)
            for segment in segments:
                if chart.kind == ChartKind.AREA:
                    points = ((segment[0][0], y(0)), *segment, (segment[-1][0], y(0)))
                    items.append(Polyline(tuple(points), color, 1, color, True, 'series'))
                elif chart.kind == ChartKind.LINE and len(segment) > 1:
                    items.append(Polyline(tuple(segment), color, role='series'))
                for xx, yy in segment:
                    items.append(Circle(xx, yy, 3.5, color))
        return Scene(chart.width, chart.height, tuple(items))
