"""pyiv composition roots. Subclass hooks to replace rendering, layout, or styling."""
from pyiv import Config, get_injector
from .chart_layout import ChartLayout
from .chart_service import ChartService
from .scene import Skin
from .renderers.base import Renderer
from .renderers.svg_renderer import SVGRenderer


class ChartConfig(Config):
    def get_renderer_class(self):
        return SVGRenderer

    def get_layout_class(self):
        return ChartLayout

    def get_skin(self):
        return Skin()

    def configure(self):
        super().configure()
        self.register(Skin, self.get_skin, singleton=True)
        self.register(Renderer, self.get_renderer_class(), singleton=True)
        self.register(ChartLayout, self.get_layout_class())
        self.register(ChartService, ChartService)


class PillowChartConfig(ChartConfig):
    def get_renderer_class(self):
        from .renderers.pillow_renderer import PillowRenderer
        return PillowRenderer

    def get_pillow_options(self):
        from .renderers.pillow_renderer import PillowOptions
        return PillowOptions()

    def configure(self):
        super().configure()
        from .renderers.pillow_renderer import PillowOptions
        self.register(PillowOptions, self.get_pillow_options, singleton=True)


def create_chart_service(config=ChartConfig) -> ChartService:
    """Create a locally scoped injector; never use a process-global registry."""
    return get_injector(config).inject(ChartService)
