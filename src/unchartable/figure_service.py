"""Injected composition service for charts inside reusable static widgets."""
from .components import Figure, LayoutContext
from .chart_layout import ChartLayout
from .renderers.base import Renderer, RenderedChart
from .widget_skin import WidgetSkin
from .graph_layout import GraphLayout
from .figure_composer import FigureComposer
from .scene import Scene, Group, Rectangle
from .skin_pack.model import SkinPack


class FigureService:
    """Reusable renderer for explicit Figure canvases and component trees.

    Obtain with create_figure_service(config). layout(figure) resolves padding,
    widgets, charts and routed graphs to a Scene; render(figure) serialises that
    scene. Both methods preserve the configured renderer, skin and skin pack.
    Reuse a service when producing multiple related figures. Use render(component)
    for a default canvas without managing services explicitly.

    >>> from unchartable import Figure, PieChart, create_figure_service
    >>> service = create_figure_service()
    >>> service.render(Figure(PieChart(('A','B'),(2,3)))).media_type
    'image/svg+xml'
    """
    def __init__(self, renderer: Renderer, layout: ChartLayout, skin: WidgetSkin, graphs: GraphLayout, skin_pack: SkinPack, composer: FigureComposer = None):
        # skin_pack is required for DI: a failing Config.get_skin_pack() must not
        # collapse to None via an optional default (see issue #15).
        self.composer=composer
        self.graphs=graphs
        self.renderer=renderer
        self.chart_layout=layout
        self.skin=skin
        self.skin_pack=skin_pack

    def layout(self, figure: Figure) -> Scene:
        """Resolve an explicit canvas and its component tree to shared geometry.

        Returns Scene with figure.width/height. Padding is applied before child
        layout; background=None leaves the outer canvas transparent. Child
        components can still draw opaque backgrounds. Invalid or cramped layout
        raises ValueError before image encoding.
        """
        p=figure.padding;w=figure.width-2*p;h=figure.height-2*p
        context=LayoutContext(self.renderer,self.chart_layout,self.skin,self.graphs,self.composer,self.skin_pack)
        items=[] if figure.background is None else [Rectangle(0,0,figure.width,figure.height,figure.background)]
        items.append(Group(figure.content.arrange(context,w,h),p,p,(0,0,w,h)))
        return Scene(figure.width,figure.height,tuple(items))

    def render(self, figure: Figure) -> RenderedChart:
        """Encode a Figure using this service's renderer, skin and graph layout.

        Returns image bytes and media type in RenderedChart, without file writes.
        Supply an explicit Figure; render(component) is the convenience entry
        point that creates a default canvas. Layout errors propagate unchanged.
        """
        return self.renderer.render(self.layout(figure))
