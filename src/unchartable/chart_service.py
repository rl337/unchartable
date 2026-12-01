"""Public service composed through pyiv, with explicit dependency boundaries."""
from .chart_model import Chart
from .chart_layout import ChartLayout
from .renderers.base import Renderer, RenderedChart
from .scene import Scene


class ChartService:
    def __init__(self, layout: ChartLayout, renderer: Renderer):
        self.chart_layout = layout
        self.renderer = renderer

    def layout(self, chart: Chart) -> Scene:
        return self.chart_layout.build(chart)

    def render(self, chart: Chart) -> RenderedChart:
        return self.renderer.render(self.layout(chart))
