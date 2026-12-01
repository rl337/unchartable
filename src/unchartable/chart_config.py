"""pyiv composition roots. Subclass hooks to replace rendering, layout, or styling."""
from pyiv import Config, get_injector
from .chart_layout import ChartLayout
from .chart_service import ChartService
from .scene import Skin
from .font_provider import FontProvider
from .schematic_symbols import SchematicSymbols
from .graph_layout import GraphLayout, GraphOptions
from .text_layout import TextLayout
from .widget_skin import WidgetSkin
from .figure_service import FigureService
from .renderers.base import Renderer
from .renderers.svg_renderer import SVGRenderer


class ChartConfig(Config):
    def get_graph_layout_class(self):
        return GraphLayout

    def get_graph_options(self):
        return GraphOptions()

    def get_schematic_symbols_class(self):
        return SchematicSymbols

    def get_font_provider_class(self):
        return FontProvider

    def get_text_layout_class(self):
        return TextLayout

    def get_renderer_class(self):
        return SVGRenderer

    def get_layout_class(self):
        return ChartLayout

    def get_widget_skin(self):
        return WidgetSkin()

    def get_skin(self):
        return self.get_widget_skin().chart_skin()

    def configure(self):
        super().configure()
        self.register(GraphLayout, self.get_graph_layout_class())
        self.register(GraphOptions, self.get_graph_options, singleton=True)
        self.register(SchematicSymbols, self.get_schematic_symbols_class(), singleton=True)
        self.register(TextLayout, self.get_text_layout_class(), singleton=True)
        self.register(FontProvider, self.get_font_provider_class(), singleton=True)
        self.register(WidgetSkin, self.get_widget_skin, singleton=True)
        self.register(FigureService, FigureService)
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
