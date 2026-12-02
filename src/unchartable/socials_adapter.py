"""Socials Plot Studio row/settings adapter; no browser or server dependency."""
from copy import copy
from dataclasses import replace
from datetime import datetime
import math
import re

from .chart_axes import Axis, Scale
from .chart_layout import ChartLayout
from .chart_model import Chart, Series, ChartKind, BarMode
from .components import LayoutContext
from .radial_charts import RingChart
from .renderers.base import Renderer
from .scene import Skin, Scene, Rectangle, Text, Group, Polyline
from .widget_skin import PaletteSkin


DIMENSIONS = {'landscape': (1600, 1000), 'square': (1200, 1200),
              'portrait': (1080, 1350), 'poster': (1800, 3200), 'board': (2400, 1800)}
from .widget_skin import NAMED_PALETTES as PALETTES, palette_skin as socials_skin


def _number(value):
    text = str(value).strip() if value is not None else ''
    if not text:
        return None
    if not re.fullmatch(r'[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?', text, re.I):
        raise ValueError(f'Not a numeric cell: {text[:40]}')
    result = float(text)
    if not math.isfinite(result):
        raise ValueError('Cells must be finite')
    return result


def socials_chart(data, settings):
    """Convert Studio ``{headers, rows}`` and chart controls without mutating them.

    Missing line samples stay missing. Continuous rows are sorted as in Studio.
    Gaussian density and highlighted scatter groups have no equivalent yet and
    fail explicitly; a count histogram is not substituted for Gaussian density.
    """
    c = settings
    if c.get('family', 'chart') != 'chart':
        raise ValueError('This adapter accepts the Socials chart family only')
    headers, rows = tuple(data['headers']), tuple(tuple(r) for r in data['rows'])
    if not headers or len(headers) > 24 or len(set(headers)) != len(headers) or any(not isinstance(h, str) or not h or len(h) > 80 for h in headers):
        raise ValueError('Expected unique nonempty headers, at most 24')
    if not rows or len(rows) > 1000 or any(len(r) != len(headers) for r in rows):
        raise ValueError('Expected 1–1000 rectangular rows')
    def column(name):
        if name not in headers:
            raise ValueError(f'Unknown column: {name}')
        return headers.index(name)
    kind = c.get('type', 'bar')
    mode = c.get('mode', {'bar': 'grouped', 'line': 'line', 'area': 'overlay', 'scatter': 'bubbles', 'pie': 'pie'}.get(kind))
    allowed = {'bar': ('grouped', 'stacked', 'share'), 'line': ('line',),
               'area': ('overlay', 'stacked', 'share'), 'scatter': ('bubbles',),
               'pie': ('pie', 'dataset-rings')}
    if kind not in allowed or mode not in allowed[kind]:
        raise ValueError(f'Unsupported Socials chart mode: {kind}/{mode}')
    if c.get('groupColumn') or c.get('highlightGroups'):
        raise ValueError('Highlighted scatter groups are not supported by this adapter')
    xi = column(c['x'])
    names = (c['y'],) if kind == 'scatter' or kind == 'pie' and mode != 'dataset-rings' else tuple(c.get('series', ()))
    if not names or len(names) > 6 or len(set(names)) != len(names):
        raise ValueError('Select one to six distinct series')
    indices = tuple(column(name) for name in names)
    continuous = kind == 'scatter' or kind not in ('bar', 'pie') and c.get('xkind', 'category') != 'category'
    date_x = continuous and c.get('xkind') == 'date' and kind != 'scatter'
    if c.get('xlog') and (not continuous or date_x):
        raise ValueError('Log X requires numeric X spacing')
    if c.get('ylog') and kind not in ('line', 'scatter'):
        raise ValueError('Log Y requires line or scatter charts')
    coords = None
    if continuous:
        from .chart_axes import coordinate
        def xvalue(row):
            raw = row[xi]
            value = coordinate(datetime.fromisoformat(str(raw).replace('Z', '+00:00'))) if date_x else _number(raw)
            if value is None:
                raise ValueError('X cells must be complete')
            return value
        if kind != 'scatter':
            rows = tuple(sorted(rows, key=xvalue))
        coords = tuple(xvalue(row) for row in rows)
    labels = tuple(str(row[xi]) for row in rows)
    # Scatter labels are observation IDs, not categorical tick labels.
    if kind == 'scatter':
        labels = tuple(f'Row {i+2}' for i in range(len(rows)))
    sizes = tuple(_number(row[column(c['size'])]) for row in rows) if kind == 'scatter' and c.get('size') else None
    series = tuple(Series(name, tuple(_number(row[i]) for row in rows), sizes=sizes) for name, i in zip(names, indices))
    if kind in ('bar', 'scatter', 'pie') or mode in ('stacked', 'share'):
        if any(v is None for s in series for v in s.values) or sizes is not None and any(v is None for v in sizes):
            raise ValueError('This chart mode requires complete observations')
    if kind in ('area', 'pie') and any(v is not None and v < 0 for s in series for v in s.values):
        raise ValueError('Area and pie charts require nonnegative values')
    if kind == 'bar' and len(rows) > 60 or kind == 'pie' and len(rows) > 6:
        raise ValueError('Use at most 60 bar categories or six pie categories')
    if kind == 'pie':
        hole = c.get('cutout', 0)
        if isinstance(hole, bool) or not isinstance(hole, (int, float)) or not 0 <= hole <= 75:
            raise ValueError('Cutout must be between 0 and 75 percent')
        if mode == 'dataset-rings' and len(series) > 1 and hole == 0:
            raise ValueError('Multiple dataset rings need a nonzero cutout')
        return RingChart(labels, series, hole=hole/100)
    width, height = DIMENSIONS[c.get('ratio', 'landscape')]
    chart = Chart(labels, series, ChartKind(kind), BarMode(mode if mode in ('stacked', 'share') else 'grouped'),
                  x_label=c.get('xlabel', ''), y_label=c.get('ylabel', ''), x_values=coords,
                  width=width, height=height,
                  x_axis=Axis(Scale('date' if date_x else 'log' if c.get('xlog') else 'linear', reverse=c.get('reverseX', False))),
                  y_axis=Axis(Scale('log' if c.get('ylog') else 'linear', reverse=c.get('reverseY', False))))
    return chart


class SocialsChartService:
    """Render Studio rows/settings using the injected backend and layout strategy."""
    def __init__(self, renderer: Renderer, charts: ChartLayout):
        self.renderer, self.charts = renderer, charts

    def layout(self, data, settings):
        model = socials_chart(data, settings)
        return self.compose(model, settings)

    def compose(self, model, settings, *, minimum_height=520):
        """Compose a validated consumer component with measured Studio captions."""
        skin = socials_skin(settings.get('skin', 'skittles'))
        palette = skin.chart_skin()
        layout = copy(self.charts)
        layout.skin = palette
        width, height = DIMENSIONS[settings.get('ratio', 'landscape')]
        side = settings.get('annotations', 'auto')
        compact = settings.get('compact', side != 'top')
        if side not in ('left', 'right', 'auto', 'top') or type(compact) is not bool:
            raise ValueError('Invalid annotation placement or compact setting')
        if side == 'auto':
            side = 'left' if compact or width > height else 'top'
        if side == 'top' and compact:
            raise ValueError('Compact height requires side annotations')
        panel_width = int(max(280, min(560, width*.27))) if side != 'top' else width-120
        caption_items = []; y = 0
        for key, size in (('title', 32), ('subtitle', 20), ('source', 16)):
            value = settings.get(key, '')
            if not isinstance(value, str):
                raise ValueError('Captions must be text')
            if not value:
                continue
            lines = []; line = ''
            for word in value.split():
                if self.renderer.measure_text(word, size) > panel_width:
                    raise ValueError('Caption word is too wide; shorten it')
                candidate = f'{line} {word}' if line else word
                if self.renderer.measure_text(candidate, size) > panel_width:
                    lines.append(line); line = word
                else:
                    line = candidate
            if line:
                lines.append(line)
            for line in lines:
                caption_items.append(Text(0, y, line, palette.text, size))
                y += math.ceil(size*1.3)
            y += 20
        if compact:
            height = max(minimum_height, y+120, 320+120)
        if height > 3200 or side != 'top' and y > height-120:
            raise ValueError('Captions exceed the available canvas')
        px = 60 if side in ('right', 'top') else 60+panel_width+48
        py = 60+y+24 if side == 'top' else 60
        pw = width-120 if side == 'top' else width-120-panel_width-48
        ph = height-py-60
        if min(pw, ph) < 320:
            raise ValueError('Captions leave insufficient chart space')
        if isinstance(model, Chart):
            chart_items = layout.build(replace(model, width=pw, height=ph)).items
        else:
            chart_items = model.arrange(LayoutContext(self.renderer, layout, skin), pw, ph)
        cx = width-60-panel_width if side == 'right' else 60
        items = [Rectangle(0, 0, width, height, palette.background),
                 Group(tuple(caption_items), cx, 60), Group(chart_items, px, py)]
        if side != 'top':
            divider = px-24 if side == 'left' else cx-24
            items.append(Polyline(((divider, 60), (divider, height-60)), palette.grid, 1))
        return Scene(width, height, tuple(items))

    def render(self, data, settings):
        return self.renderer.render(self.layout(data, settings))
