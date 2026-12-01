"""Studio scientific-panel compatibility with explicit coordinates and masks."""
from copy import deepcopy
from dataclasses import dataclass
import json
import math
import re

from .chart_layout import ChartLayout
from .chart_model import finite_number
from .connection_palette import blend
from .renderers.base import Renderer
from .scene import Rectangle, Polyline, Circle, Text
from .socials_adapter import SocialsChartService


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _label(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 180


def _increasing(values):
    if not isinstance(values, (tuple, list)) or not values:
        return False
    for value in values:
        finite_number(value)
    return all(b > a for a, b in zip(values, values[1:])) and math.isfinite(values[-1]-values[0])


def socials_panels(value):
    """Validate a studio.panels v1 document without normalization or resampling."""
    serialized = value if isinstance(value, str) else json.dumps(value, allow_nan=False)
    _require(len(serialized.encode()) <= 2_000_000, 'Panel document exceeds 2 MB')
    d = json.loads(serialized)
    _require(d.get('format') == 'studio.panels' and type(d.get('version')) is int and d['version'] == 1, 'Expected studio.panels version 1')
    edges, x = d.get('xEdges'), d.get('x')
    _require(_increasing(edges) and 2 <= len(edges) <= 1001, 'Expected 1–1000 increasing bins')
    n = len(edges)-1
    _require(_increasing(x) and len(x) == n and all(edges[i] <= v <= edges[i+1] for i, v in enumerate(x)), 'Samples must remain inside their bins')
    _require(_label(d.get('xLabel')) and _label(d.get('missingLabel')), 'Define X units and missing-data meaning')
    panels, scales = d.get('panels'), d.get('scales', [])
    _require(isinstance(panels, list) and 1 <= len(panels) <= 6 and isinstance(scales, list) and len(scales) <= 6, 'Use 1–6 panels and at most six scales')
    scale_map = {}
    for scale in scales:
        _require(_label(scale.get('id')) and scale['id'] not in scale_map, 'Duplicate or invalid scale ID')
        _require(scale.get('kind') in ('sequential', 'diverging') and _increasing(scale.get('domain')) and len(scale['domain']) == 2, 'Invalid color scale domain')
        _require(_label(scale.get('unit')) and scale.get('outOfRange') == 'clamp', 'Scales require units and explicit clipping')
        diverging = scale['kind'] == 'diverging'
        _require(not diverging or scale['domain'][0] < 0 and scale['domain'][1] == -scale['domain'][0], 'Diverging scales must be symmetric')
        colors = scale.get('colors', [])
        _require(len(colors) == (3 if diverging else 2) and all(isinstance(c, str) and re.fullmatch(r'canvas|series-[1-6]|#[0-9a-fA-F]{6}', c) for c in colors), 'Invalid scale colors')
        scale_map[scale['id']] = scale
    ids = set(); labels = {}; styles = {}; stack_ids = None; cells = 0
    for panel in panels:
        _require(_label(panel.get('id')) and panel['id'] not in ids, 'Duplicate or invalid panel ID')
        ids.add(panel['id'])
        _require(all(_label(panel.get(k)) for k in ('title', 'unit', 'yLabel')), 'Panels need titles, labels and units')
        kind = panel.get('kind')
        _require(kind in ('line', 'stacked-area', 'heatmap'), 'Unknown panel kind')
        series = panel.get('rows' if kind == 'heatmap' else 'series')
        _require(isinstance(series, list) and 1 <= len(series) <= (24 if kind == 'heatmap' else 12), 'Invalid panel series count')
        local_ids = []
        for s in series:
            _require(_label(s.get('id')) and _label(s.get('label')) and s['id'] not in local_ids, 'Duplicate or invalid series ID')
            local_ids.append(s['id'])
            _require(s['id'] not in labels or labels[s['id']] == s['label'], 'Reused series IDs must retain labels')
            labels[s['id']] = s['label']
            _require(isinstance(s.get('values'), list) and len(s['values']) == n, 'Series dimensions must match bins')
            for v in s['values']:
                if v is not None:
                    finite_number(v)
            _require(type(s.get('dashed', False)) is bool, 'Dashed must be boolean')
            if kind == 'line':
                _require(s['id'] not in styles or styles[s['id']] == s.get('dashed', False), 'Reused line IDs must retain dash styles')
                styles[s['id']] = s.get('dashed', False)
            cells += n
        if kind == 'heatmap':
            _require(panel.get('scale') in scale_map and scale_map[panel['scale']]['unit'] == panel['unit'], 'Heatmaps require a scale with matching units')
        else:
            _require(_increasing(panel.get('domain')) and len(panel['domain']) == 2, 'Panels need explicit Y domains')
            _require(all(v is None or panel['domain'][0] <= v <= panel['domain'][1] for s in series for v in s['values']), 'Values fall outside the Y domain')
        if kind == 'stacked-area':
            _require(panel['domain'] == [0, 100] and panel['unit'] == '%', 'Shares require [0,100] and percent units')
            _require(stack_ids is None or stack_ids == local_ids, 'Share series order must match')
            stack_ids = local_ids
            for row in zip(*(s['values'] for s in series)):
                _require(all(v is None for v in row) or all(v is not None for v in row) and abs(sum(row)-100) <= 1e-8, 'Share bins must be entirely missing or sum to 100 without normalization')
    _require(cells <= 120_000, 'Too many panel data cells')
    markers = d.get('markers', [])
    _require(isinstance(markers, list) and len(markers) <= 8, 'Use at most eight markers')
    for marker in markers:
        finite_number(marker.get('x'))
        _require(edges[0] <= marker['x'] <= edges[-1] and _label(marker.get('label')), 'Invalid vertical marker')
    return SocialsPanels(d)


def _dashed(points, color, width=2, on=8, off=6):
    # Continuous dash phase across a polyline, reset only at a missing-data gap.
    result = []; distance = 0
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b); at = 0
        while at < length:
            phase = distance % (on+off)
            step = min(length-at, (on if phase < on else on+off)-phase)
            if step < 1e-9:
                step = min(length-at, 1e-8)
            if phase < on:
                point = lambda t: tuple(a[i]+(b[i]-a[i])*t/length for i in (0, 1))
                result.append(Polyline((point(at), point(at+step)), color, width))
            at += step; distance += step
    return result


@dataclass(frozen=True)
class SocialsPanels:
    document: dict
    band_palette: str = 'skin'
    missing_color: str = '#969ba4'

    @property
    def minimum_height(self):
        return sum(self._height(p)+115 for p in self.document['panels'])+150

    @staticmethod
    def _height(p):
        series = p.get('rows', p.get('series'))
        return max(220 if p['kind'] != 'line' else 160, len(series)*24)

    def arrange(self, context, width, height):
        d = self.document; skin = context.skin.chart_skin(); items = []
        _require(height >= self.minimum_height-120, 'Scientific panels require more height')
        labels = [row['label'] for p in d['panels'] if p['kind'] == 'heatmap' for row in p['rows']]
        left = max(70, max((context.renderer.measure_text(t, 13)+12 for t in labels), default=0))
        legend_labels = [s['label']+(' (dashed)' if s.get('dashed') else '') for p in d['panels'] if p['kind'] != 'heatmap' for s in p['series']]
        reserve = max(120, max((context.renderer.measure_text(t, 13)+30 for t in legend_labels), default=0))
        right = width-reserve
        _require(right-left >= 300, 'Panel labels leave insufficient horizontal space')
        sx = lambda v: left+(v-d['xEdges'][0])/(d['xEdges'][-1]-d['xEdges'][0])*(right-left)
        scales = {s['id']: s for s in d.get('scales', [])}
        def color(v, scale):
            def resolve(c):
                return skin.background if c == 'canvas' else skin.colors[int(c[-1])-1] if c.startswith('series-') else c
            stops = tuple(resolve(c) for c in scale['colors'])
            t = max(0, min(1, (v-scale['domain'][0])/(scale['domain'][1]-scale['domain'][0])))
            return blend(stops[0], stops[1], t) if len(stops) == 2 else blend(stops[0], stops[1], 2*t) if t <= .5 else blend(stops[1], stops[2], 2*t-1)
        line_ids = list(dict.fromkeys(s['id'] for p in d['panels'] if p['kind'] == 'line' for s in p['series']))
        line_colors = {key: skin.colors[5 if i == 1 else i % len(skin.colors)] for i, key in enumerate(line_ids)}
        top = 0
        for panel in d['panels']:
            ph = self._height(panel); y = top+48; bottom = y+ph
            heading = f"{panel['title']} — {panel['yLabel']} [{panel['unit']}]"
            _require(context.renderer.measure_text(heading, 16) <= width, 'Panel heading does not fit')
            items.append(Text(0, top, heading, skin.text, 16))
            items.append(Rectangle(left, y, right-left, ph, self.missing_color if panel['kind'] == 'heatmap' else skin.background))
            if panel['kind'] == 'heatmap':
                scale = scales[panel['scale']]; rh = ph/len(panel['rows'])
                for j, row in enumerate(panel['rows']):
                    ry = bottom-(j+1)*rh
                    items.append(Text(left-10, ry+rh/2-7, row['label'], skin.text, 13, 'end'))
                    for i, v in enumerate(row['values']):
                        if v is not None:
                            items.append(Rectangle(sx(d['xEdges'][i]), ry, sx(d['xEdges'][i+1])-sx(d['xEdges'][i]), rh, color(v, scale), role='panel-heatmap-cell'))
                for i in range(100):
                    v = scale['domain'][1]-(i+.5)/100*(scale['domain'][1]-scale['domain'][0])
                    items.append(Rectangle(right+16, y+i*ph/100, 12, ph/100+.05, color(v, scale)))
                items += [Text(right+36, y, f"≥ {scale['domain'][1]:g}", skin.text, 12), Text(right+36, bottom-14, f"≤ {scale['domain'][0]:g}", skin.text, 12)]
            else:
                series = panel['series']; low, high = panel['domain']
                sy = lambda v: bottom-(v-low)/(high-low)*ph
                for i in range(len(d['x'])):
                    if all(s['values'][i] is None for s in series):
                        items.append(Rectangle(sx(d['xEdges'][i]), y, sx(d['xEdges'][i+1])-sx(d['xEdges'][i]), ph, self.missing_color, role='panel-missing-bin'))
                for j in range(5):
                    v = low+(high-low)*j/4
                    items += [Polyline(((left, sy(v)), (right, sy(v))), skin.grid, 1), Text(left-10, sy(v)-7, f'{v:g}', skin.text, 12, 'end')]
                if panel['kind'] == 'line':
                    colors = [line_colors[s['id']] for s in series]
                    for s, ink in zip(series, colors):
                        run = []
                        for i, v in enumerate([*s['values'], None]):
                            if v is not None:
                                run.append((sx(d['x'][i]), sy(v)))
                            else:
                                if len(run) > 1:
                                    items.extend(_dashed(run, ink, 3) if s.get('dashed') else [Polyline(tuple(run), ink, 3)])
                                elif run:
                                    items.append(Circle(*run[0], 3, ink))
                                run = []
                else:
                    anchors = ('#ef5350', '#ff9800', '#fdd835', '#4caf50', '#2196f3', '#5c6bc0', '#ba68c8')
                    colors = []
                    for j in range(len(series)):
                        t = .5 if len(series) == 1 else j/(len(series)-1)
                        at = t*6; index = min(int(at), 5)
                        colors.append(blend(anchors[index], anchors[index+1], at-index) if self.band_palette == 'roy-g-biv' else blend(blend(skin.colors[0], skin.colors[3], t), skin.background if j % 2 else skin.text, .42 if j % 2 else .24))
                    for i in range(len(d['x'])):
                        total = 0
                        for s, ink in zip(series, colors):
                            v = s['values'][i]
                            if v is not None:
                                total += v
                                items.append(Rectangle(sx(d['xEdges'][i]), sy(total), sx(d['xEdges'][i+1])-sx(d['xEdges'][i]), v/100*ph, ink, role='panel-share-bin'))
                for j, (s, ink) in enumerate(zip(series, colors)):
                    items += [Rectangle(right+12, y+j*24+3, 10, 10, ink), Text(right+28, y+j*24, s['label']+(' (dashed)' if s.get('dashed') else ''), skin.text, 13)]
            for j in range(5):
                v = d['xEdges'][0]+(d['xEdges'][-1]-d['xEdges'][0])*j/4
                items.append(Text(sx(v), bottom+12, f'{v:g}', skin.text, 12, 'middle'))
            for marker in d.get('markers', []):
                items.extend(_dashed(((sx(marker['x']), y), (sx(marker['x']), bottom)), skin.text))
            top = bottom+67
        _require(context.renderer.measure_text(d['xLabel'], 16) <= right-left, 'X axis label does not fit')
        items.append(Text((left+right)/2, top-12, d['xLabel'], skin.text, 16, 'middle'))
        return tuple(items)


class SocialsPanelService(SocialsChartService):
    def __init__(self, renderer: Renderer, charts: ChartLayout):
        super().__init__(renderer, charts)

    def layout(self, document, settings):
        from dataclasses import replace
        from .scene import Skin
        model = socials_panels(document)
        name = settings.get('bandPalette', 'skin')
        _require(name in ('skin', 'roy-g-biv'), 'Unknown band palette')
        mask = settings.get('skin', {}).get('mask', '#969ba4') if isinstance(settings.get('skin'), dict) else '#969ba4'
        Skin(colors=(mask,))
        model = replace(model, band_palette=name, missing_color=mask)
        _require(settings.get('annotations') != 'top', 'Scientific panels require side annotations')
        captions = deepcopy(settings)
        captions['annotations'] = settings.get('annotations', 'left')
        if captions['annotations'] == 'auto':
            captions['annotations'] = 'left'
        captions['subtitle'] = ' '.join(filter(None, [settings.get('subtitle', ''), model.document['missingLabel'],
            *(f"Dashed marker: {m['label']} at {m['x']:g}." for m in model.document.get('markers', [])),
            'Share areas show supplied percentages in explicit bins.' if any(p['kind'] == 'stacked-area' for p in model.document['panels']) else '']))
        return self.compose(model, captions, minimum_height=model.minimum_height)
