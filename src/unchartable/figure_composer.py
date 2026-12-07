"""Native measured figure composition, independent of consumer settings."""
from dataclasses import dataclass, replace
from copy import copy
import math
from .chart_model import Chart
from .chart_layout import ChartLayout
from .components import LayoutContext, label
from .graph_layout import GraphLayout
from .widget_skin import WidgetSkin
from .renderers.base import Renderer
from .scene import Scene, Rectangle, Text, Group, Polyline
from .skin_pack.model import SkinPack


@dataclass(frozen=True)
class CompositionOptions:
    """Explicit native canvas and caption policy, in scene units.

    width/height default to 1600/1000; side is auto/left/right/top. compact=True
    fits side-caption height to content, plot minima and minimum_height (520).
    Titles, subtitles, sources and annotation entries are measured before layout.
    Fixed canvases reject overflow; text is never silently shrunk or discarded.

    >>> from unchartable import CompositionOptions
    >>> CompositionOptions(side='right').minimum_height
    520
    """
    width: int = 1600
    height: int = 1000
    side: str = 'auto'
    compact: bool = True
    minimum_height: int = 520
    title: str = ''
    subtitle: str = ''
    source: str = ''
    entries: tuple = ()

    def __post_init__(self):
        if any(type(v) is not int or not 64<=v<=4096 for v in (self.width,self.height)):
            raise ValueError('Composition dimensions must be integers from 64 to 4096')
        if self.side not in ('auto','left','right','top') or type(self.compact) is not bool:
            raise ValueError('Invalid caption placement or compact policy')
        if type(self.minimum_height) is not int or not 0<=self.minimum_height<=3200:
            raise ValueError('minimum_height must be an integer from 0 to 3200')
        for value in (self.title,self.subtitle,self.source): label(value)
        object.__setattr__(self,'entries',tuple(self.entries))


def compose_figure(model, options, context):
    """Pure layout shared by native composed figures and rendering services."""
    skin = context.skin
    palette = skin.chart_skin()
    layout = copy(context.charts)
    layout.skin = palette
    width, height = options.width, options.height
    side = options.side
    compact = options.compact
    if side not in ('left', 'right', 'auto', 'top') or type(compact) is not bool:
        raise ValueError('Invalid annotation placement or compact setting')
    if side == 'auto':
        side = 'left' if compact or width > height else 'top'
    if side == 'top' and compact:
        raise ValueError('Compact height requires side annotations')
    panel_width = int(max(280, min(560, width*.27))) if side != 'top' else width-120
    caption_items = []; y = 0
    for key, size in (('title', 32), ('subtitle', 20), ('source', 16)):
        value = getattr(options, key)
        if not isinstance(value, str):
            raise ValueError('Captions must be text')
        if not value:
            continue
        lines = []; line = ''
        for word in value.split():
            if context.renderer.measure_text(word, size) > panel_width:
                raise ValueError('Caption word is too wide; shorten it')
            candidate = f'{line} {word}' if line else word
            if context.renderer.measure_text(candidate, size) > panel_width:
                lines.append(line); line = word
            else:
                line = candidate
        if line:
            lines.append(line)
        for line in lines:
            caption_items.append(Text(0, y, line, palette.text, size))
            y += math.ceil(size*1.3)
        y += 20
    from .figure_annotations import annotation_layout
    extra = options.entries + tuple(getattr(model,'annotation_items',()))
    annotation_items, y = annotation_layout(extra, context.renderer, palette, panel_width, y)
    caption_items.extend(annotation_items)
    if compact:
        height = max(options.minimum_height, getattr(model, "minimum_height", 0), y+120, 320+120)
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
        chart_items = getattr(model,'arrange_plot',model.arrange)(LayoutContext(context.renderer, layout, skin, context.graphs, context.composer, context.skin_pack), pw, ph)
    cx = width-60-panel_width if side == 'right' else 60
    items = [Rectangle(0, 0, width, height, palette.background),
             Group(tuple(caption_items), cx, 60), Group(chart_items, px, py)]
    if side != 'top':
        divider = px-24 if side == 'left' else cx-24
        items.append(Polyline(((divider, 60), (divider, height-60)), palette.grid, 1))
    return Scene(width, height, tuple(items))


class FigureComposer:
    """Injected composition service for native models and measured captions.

    Obtain with create_figure_composer(config). layout(model, options) returns a
    Scene; render(model, options) encodes it with the configured backend. Both
    retain configured fonts, graph services and skin. No consumer schema is used.

    >>> from unchartable import create_figure_composer, PieChart
    >>> create_figure_composer().render(PieChart(('A','B'),(2,3))).media_type
    'image/svg+xml'
    """
    def __init__(self, renderer: Renderer, charts: ChartLayout, skin: WidgetSkin, graphs: GraphLayout, skin_pack: SkinPack):
        # Required so pyiv does not treat a failing SkinPack provider as optional.
        self.renderer, self.charts, self.skin, self.graphs = renderer, charts, skin, graphs
        self.skin_pack = skin_pack

    def layout(self, model, options=CompositionOptions(), *, context=None):
        context = context or LayoutContext(self.renderer,self.charts,self.skin,self.graphs,self,self.skin_pack)
        return compose_figure(model,options,context)

    def render(self, model, options=CompositionOptions()):
        return self.renderer.render(self.layout(model,options))
