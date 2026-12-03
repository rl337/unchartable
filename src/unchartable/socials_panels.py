"""Compatibility translation for scientific-panel documents; drawing is native."""
from copy import deepcopy
from dataclasses import dataclass
import json
from .chart_layout import ChartLayout
from .renderers.base import Renderer
from .socials_adapter import SocialsChartService
from .figure_composer import FigureComposer
from .scientific_panels import (ScientificPanels, ScientificPanel, PanelSeries, PanelScale,
                                PanelMarker, validate_panel_data, _require)


def socials_panels(value):
    """Validate a studio.panels v1 document without normalization or resampling."""
    serialized=value if isinstance(value,str) else json.dumps(value,allow_nan=False)
    _require(len(serialized.encode())<=2_000_000,'Panel document exceeds 2 MB')
    document=json.loads(serialized)
    _require(document.get('format')=='studio.panels' and type(document.get('version')) is int and document['version']==1,'Expected studio.panels version 1')
    validate_panel_data(document)
    return SocialsPanels(document)


@dataclass(frozen=True)
class SocialsPanels:
    document: dict
    band_palette: str = 'skin'
    missing_color: str = '#969ba4'

    def to_native(self):
        d=self.document
        panels=[]
        for panel in d['panels']:
            rows=tuple(PanelSeries(row['id'],row['label'],tuple(row['values']),row.get('dashed',False)) for row in panel.get('rows',panel.get('series',())))
            panels.append(ScientificPanel(panel['id'],panel['title'],panel['unit'],panel['yLabel'],rows,
                          'shares' if panel['kind']=='stacked-area' else panel['kind'],panel.get('domain'),panel.get('scale')))
        scales=tuple(PanelScale(v['id'],v['domain'],v['unit'],v['colors'],v['kind'],v.get('midpoint'),v.get('transform','linear'),v.get('linearThreshold',1)) for v in d.get('scales',()))
        markers=tuple(PanelMarker(v['x'],v['label']) for v in d.get('markers',()))
        return ScientificPanels(d['xEdges'],d['x'],tuple(panels),d['xLabel'],d['missingLabel'],scales,markers,self.band_palette,self.missing_color)

    @property
    def minimum_height(self):
        return self.to_native().minimum_height

    def arrange(self,context,width,height):
        return self.to_native().arrange(context,width,height)


class SocialsPanelService(SocialsChartService):
    def __init__(self, renderer: Renderer, charts: ChartLayout, composer: FigureComposer = None):
        super().__init__(renderer, charts, composer)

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
