"""Public service composed through pyiv, with explicit dependency boundaries."""
from .chart_model import Chart
from .chart_layout import ChartLayout
from .renderers.base import Renderer, RenderedChart
from .scene import Scene


class ChartService:
    """Reusable Cartesian-chart renderer with explicitly injected dependencies.

    Obtain with create_chart_service(config), not by manually constructing layout
    and renderer dependencies. layout(chart) returns the shared Scene;
    render(chart) returns RenderedChart bytes. Reuse the service for many charts.
    For components or composed layouts, use FigureService or the render() facade.

    >>> from unchartable import Chart, Series, create_chart_service
    >>> service = create_chart_service()
    >>> service.render(Chart(('A',), (Series('Count',(2,)),))).media_type
    'image/svg+xml'
    """
    def __init__(self, layout: ChartLayout, renderer: Renderer):
        self.chart_layout = layout
        self.renderer = renderer

    def layout(self, chart: Chart) -> Scene:
        """Resolve chart axes and geometry to a Scene without encoding an image.

        chart supplies data, captions and canvas dimensions. Returns Scene with
        the same dimensions. ValueError indicates invalid data or layout that
        cannot fit; renderer-specific encoding happens only in render().
        """
        return self.chart_layout.build(chart)

    def render(self, chart: Chart) -> RenderedChart:
        """Encode a Chart with this service's configured renderer.

        Returns RenderedChart(data=bytes, media_type=str). No files are written.
        For radial charts or other components use FigureService or render().
        Validation/layout errors propagate as ValueError.
        """
        return self.renderer.render(self.layout(chart))
