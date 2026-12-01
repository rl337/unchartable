"""Injected composition service for charts inside reusable static widgets."""
from .components import Figure, LayoutContext
from .chart_layout import ChartLayout
from .renderers.base import Renderer
from .widget_skin import WidgetSkin
from .graph_layout import GraphLayout
from .scene import Scene, Group, Rectangle


class FigureService:
    def __init__(self, renderer: Renderer, layout: ChartLayout, skin: WidgetSkin, graphs: GraphLayout):
        self.graphs=graphs
        self.renderer=renderer
        self.chart_layout=layout
        self.skin=skin

    def layout(self, figure: Figure) -> Scene:
        p=figure.padding;w=figure.width-2*p;h=figure.height-2*p
        context=LayoutContext(self.renderer,self.chart_layout,self.skin,self.graphs)
        items=[] if figure.background is None else [Rectangle(0,0,figure.width,figure.height,figure.background)]
        items.append(Group(figure.content.arrange(context,w,h),p,p,(0,0,w,h)))
        return Scene(figure.width,figure.height,tuple(items))

    def render(self, figure: Figure):
        return self.renderer.render(self.layout(figure))
