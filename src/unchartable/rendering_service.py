"""One injected input-dispatch boundary shared by single and repeated rendering."""
import math
from .chart_model import Chart
from .components import Figure, LayoutContext
from .scene import Scene
from .chart_service import ChartService
from .figure_service import FigureService
from .scene_service import SceneService


class RenderingService:
    """Resolve Chart, Figure, Component or Scene through existing typed services.

    Config supplies this injectable through get_rendering_service_class(). Both
    render() and RenderSession use layout(), including compact component height.
    Raw scenes receive SceneService validation; native models retain their own
    limits. Domain models neither construct injectors nor select backends.

    >>> from unchartable import render, Scene
    >>> render(Scene(64,64,())).media_type
    'image/svg+xml'
    """
    def __init__(self, charts: ChartService, figures: FigureService, scenes: SceneService):
        self.charts,self.figures,self.scenes=charts,figures,scenes

    def layout(self,value):
        if isinstance(value,Scene): return self.scenes.layout(value)
        if isinstance(value,Chart): return self.charts.layout(value)
        return self.figures.layout(self.figure(value))

    def figure(self,value):
        if not isinstance(value,Figure):
            if not callable(getattr(value,'arrange',None)):
                raise TypeError('Expected Chart, Figure, Scene or Component')
            context=LayoutContext(self.figures.renderer,self.figures.chart_layout,
                                  self.figures.skin,self.figures.graphs,self.figures.composer,
                                  self.figures.skin_pack)
            height=max(64,math.ceil(value.preferred_height(context,1232))+48) if callable(getattr(value,'preferred_height',None)) else 800
            value=Figure(value,height=height)
        return value

    def render(self,value):
        # Preserve custom service render hooks for the convenience API.
        if isinstance(value,Chart): return self.charts.render(value)
        if isinstance(value,Figure): return self.figures.render(value)
        if isinstance(value,Scene): return self.scenes.render(value)
        return self.figures.render(self.figure(value))
