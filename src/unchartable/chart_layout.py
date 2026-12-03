"""Resolve values to shared drawing geometry before selecting an output format."""
import math
from .chart_model import Chart, ChartKind, BarMode
from .scene import Skin, Scene, Rectangle, Polyline, Circle, Text, Group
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

    def build(self, chart: Chart, margins=None) -> Scene:
        skin = self.skin
        items = [Rectangle(0, 0, chart.width, chart.height, skin.background)]
        intervals = bar_intervals(chart) if chart.bar_mode != BarMode.GROUPED else None
        values = [v for row in intervals for pair in row for v in pair] if intervals else [v for s in chart.series for v in s.values if v is not None]
        low, high = chart.y_axis.scale.resolve(values, any((s.kind or chart.kind) in (ChartKind.BAR, ChartKind.AREA) for s in chart.series))
        pairs = chart.y_axis.tick_pairs((low, high))
        tick_values, tick_labels = zip(*pairs) if pairs else ((), ())
        if chart.bar_mode == BarMode.SHARE:
            tick_labels = [label + '%' for label in tick_labels]
        left = max(64, max((self.renderer.measure_text(t, 14) for t in tick_labels), default=0) + 24)
        legends=[]
        for si,series in enumerate(chart.series):
            default=skin.colors[si%len(skin.colors)]
            legends.append((series.name,default))
            if series.colors:
                for i,color in enumerate(series.colors):
                    if color is not None and series.values[i] is not None:
                        entry=((series.color_labels[i] if series.color_labels else chart.categories[i]) or series.name,color)
                        if entry not in legends:legends.append(entry)
        legend_width = max(self.renderer.measure_text(name,14) for name,_ in legends)+40
        right = chart.width - legend_width - 28
        if margins is not None:
            left, reserved_right = margins
            right = chart.width-reserved_right
        from .label_layout import label_lines, label_extent
        captions=chart.categories if chart.x_values is None else tuple(label for _,label in chart.x_axis.tick_pairs(chart.x_axis.scale.resolve(chart.x_values)))
        blocks=[label_lines(self.renderer,t,chart.x_axis.label_wrap) for t in captions]
        extent=max((label_extent(self.renderer,b,chart.x_axis.label_angle)[1] for b in blocks),default=14)
        top, bottom = 86, chart.height-max(76,math.ceil(extent)+64)
        if right-left < 160 or 90+len(legends)*26 > bottom:
            raise ValueError('Labels or legend do not fit; use a larger canvas or shorter labels')
        for caption, size, available in ((chart.title, 20, chart.width-48), (chart.y_axis.label or chart.y_label, 14, right-left)):
            if self.renderer.measure_text(caption, size) > available:
                raise ValueError('Caption does not fit; increase width or shorten caption')
        if self.renderer.measure_text(chart.x_axis.label or chart.x_label, 14) > right-left:
            raise ValueError('X-axis label does not fit')
        items += [Text(24, 18, chart.title, skin.text, 20), Text(left, 56, chart.y_axis.label or chart.y_label, skin.text)]
        y = lambda v: bottom - chart.y_axis.scale.fraction(v, (low, high))*(bottom-top)
        for value, label in zip(tick_values, tick_labels):
            yy = y(value)
            items += [Polyline(((left, yy), (right, yy)), skin.grid, 1), Text(left-10, yy-7, label, skin.text, anchor='end')]
        items.append(Polyline(((left, top), (left, bottom), (right, bottom)), skin.text, 1))
        if low <= 0 <= high:
            items.append(Polyline(((left, y(0)), (right, y(0))), skin.text, 1))
        n = len(chart.categories)
        if chart.x_values is not None:
            xmin, xmax = chart.x_axis.scale.resolve(chart.x_values)
            xposition = lambda x: left+chart.x_axis.scale.fraction(x, (xmin, xmax))*(right-left)
            xs = [xposition(x) for x in chart.x_values]
            axis_pairs = [(xposition(x), label) for x, label in chart.x_axis.tick_pairs((xmin, xmax))]
        else:
            xs = [left+(i+.5)*(right-left)/n for i in range(n)]
            if chart.x_axis.scale.reverse:
                xs.reverse()
            axis_pairs = list(zip(xs, chart.categories))
        previous_end = -math.inf
        for xx, caption in sorted(axis_pairs):
            lines=label_lines(self.renderer,caption,chart.x_axis.label_wrap)
            w,h=label_extent(self.renderer,lines,chart.x_axis.label_angle)
            half=w/2
            if chart.x_axis.label_overflow=='error' and (xx-half<previous_end+6 or xx-half<0 or xx+half>chart.width):
                raise ValueError('X-axis labels overlap; wrap/rotate labels, enlarge canvas or select clip')
            previous_end=xx+half
            from .label_layout import label_items
            geometry=label_items(lines,chart.x_axis.label_angle,skin.text,self.renderer)
            if chart.x_axis.label_overflow=='clip' and (right-left)/n<=6:raise ValueError('Category slots need more than 6 units for clipping; enlarge canvas')
            clipping=(-(right-left)/n/2+3,0,(right-left)/n-6,h+2) if chart.x_axis.label_overflow=='clip' else None
            if chart.x_axis.label_wrap is None and chart.x_axis.label_angle==0 and clipping is None:
                from dataclasses import replace
                items.extend(replace(item,x=item.x+xx,y=item.y+bottom+14) for item in geometry)
            else:items.append(Group(geometry,xx,bottom+14,clipping))
        items.append(Text((left+right)/2, chart.height-25, chart.x_axis.label or chart.x_label, skin.text, anchor='middle'))
        for li,(name,color) in enumerate(legends):
            items += [Rectangle(right+24,top+li*26,12,12,color),Text(right+44,top+li*26,name,skin.text)]
        data_items = []
        for si, series in enumerate(chart.series):
            color = skin.colors[si % len(skin.colors)]
            kind = series.kind or chart.kind
            if kind == ChartKind.BAR:
                bar_rows = intervals or [[(0, s.values[i] or 0) for s in chart.series] for i in range(len(chart.categories))]
                slot = (right-left)/n
                grouped = chart.bar_mode == BarMode.GROUPED
                bar_indices = [i for i, s in enumerate(chart.series) if (s.kind or chart.kind) == ChartKind.BAR]
                width = slot*.8/(len(bar_indices) if grouped else 1)
                for i, row in enumerate(bar_rows):
                    if series.values[i] is None:continue
                    start, end = row[si]
                    xx = xs[i]-slot*.4+(bar_indices.index(si)*width if grouped else 0)
                    data_items.append(Rectangle(xx, min(y(start), y(end)), width*.94 if grouped else width, abs(y(end)-y(start)), (series.colors[i] if series.colors else None) or color, 'bar'))
                continue
            if kind == ChartKind.AREA and intervals is not None:
                upper = [(xx, y(row[si][1])) for xx, row in zip(xs, intervals)]
                lower = [(xx, y(row[si][0])) for xx, row in zip(xs, intervals)]
                data_items.append(Polyline(tuple(upper + lower[::-1]), color, 1, color, True, 'series'))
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
                if kind == ChartKind.AREA:
                    points = ((segment[0][0], y(0)), *segment, (segment[-1][0], y(0)))
                    data_items.append(Polyline(tuple(points), color, 1, color, True, 'series'))
                elif kind == ChartKind.LINE and len(segment) > 1:
                    data_items.append(Polyline(tuple(segment), color, role='series'))
                for xx, yy in segment:
                    if series.sizes is None and series.marker_radius > 0:
                        data_items.append(Circle(xx, yy, series.marker_radius, color))
            if series.sizes is not None:
                for xx, value, area in zip(xs, series.values, series.sizes):
                    if value is not None and area > 0:
                        data_items.append(Circle(xx, y(value), math.sqrt(area/math.pi), color))
        for annotation in chart.annotations:
            xx = xposition(annotation.x) if chart.x_values is not None else left+(annotation.x+.5)*(right-left)/n
            yy = y(annotation.y)
            available = min(annotation.max_width, right-left)
            lines = []; line = ''
            for word in annotation.text.split():
                if self.renderer.measure_text(word, 14) > available:
                    raise ValueError('Annotation word is wider than its text box')
                candidate = (line+' '+word).strip()
                if self.renderer.measure_text(candidate, 14) > available:
                    lines.append(line); line = word
                else:
                    line = candidate
            if line: lines.append(line)
            if len(lines)*20 > bottom-top:
                raise ValueError('Annotation is taller than the plot')
            tx = max(left, min(xx+8, right-available))
            ty = max(top, min(yy-20, bottom-len(lines)*20))
            data_items.append(Circle(xx, yy, 4, skin.text))
            data_items.extend(Text(tx, ty+i*20, line, skin.text) for i, line in enumerate(lines))
        if chart.x_axis.scale.domain is not None or chart.y_axis.scale.domain is not None:
            items.append(Group(tuple(data_items), clip=(left, top, right-left, bottom-top)))
        else:
            items.extend(data_items)
        return Scene(chart.width, chart.height, tuple(items))
