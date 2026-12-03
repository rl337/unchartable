"""pyiv composition roots. Subclass hooks to replace rendering, layout, or styling."""
from pyiv import Config, get_injector
from .chart_layout import ChartLayout
from .chart_service import ChartService
from .scene import Skin
from .font_provider import FontProvider
from .schematic_symbols import SchematicSymbols
from .graph_layout import GraphLayout, GraphOptions
from .connection_skin import ConnectionSkin
from .text_layout import TextLayout
from .widget_skin import WidgetSkin
from .figure_service import FigureService
from .renderers.base import Renderer
from .renderers.svg_renderer import SVGRenderer


class ChartConfig(Config):
    """SVG composition root for the public rendering services.

    Pass this class (not an instance) to render(), create_chart_service() or
    create_figure_service(). Each call to a factory creates a local pyiv injector.
    Subclass get_widget_skin() for component/diagram styling, get_skin() for bare
    Cartesian charts, get_connection_skin() for routed lines, or
    get_font_provider_class() for explicitly supplied fonts. The default
    get_skin() delegates to get_widget_skin().chart_skin(), so overriding the
    widget skin is the consistent way to style both chart and figure rendering.

    get_renderer_class(), get_layout_class() and get_graph_layout_class() are
    advanced replacement hooks. When overriding configure(), call super().configure()
    to preserve the built-in registrations. Models remain independent of pyiv.

    >>> from unchartable import ChartConfig, AquaSkin, PieChart, render
    >>> class ReportConfig(ChartConfig):
    ...     def get_widget_skin(self):
    ...         return AquaSkin()
    >>> render(PieChart(('A','B'),(2,3)), config=ReportConfig).media_type
    'image/svg+xml'
    """
    def get_figure_composer_class(self):
        from .figure_composer import FigureComposer
        return FigureComposer

    def get_resolved_scene_service_class(self):
        from .resolved_scene import ResolvedSceneService
        return ResolvedSceneService

    def get_rendering_service_class(self):
        from .rendering_service import RenderingService
        return RenderingService

    def get_render_session_class(self):
        from .render_session import RenderSession
        return RenderSession

    def get_render_cache_options(self):
        from .render_session import RenderCacheOptions
        return RenderCacheOptions()

    def get_scene_service_class(self):
        from .scene_service import SceneService
        return SceneService

    def get_scene_limits(self):
        from .scene_service import SceneLimits
        return SceneLimits()

    def get_socials_service_class(self):
        from .socials_adapter import SocialsChartService
        return SocialsChartService

    def get_socials_panel_service_class(self):
        from .socials_panels import SocialsPanelService
        return SocialsPanelService

    def get_neostudio_service_class(self):
        return self.get_resolved_scene_service_class()

    def get_submediant_service_class(self):
        from .submediant_adapter import SubmediantDiagramService
        return SubmediantDiagramService

    def get_connection_skin(self):
        return ConnectionSkin()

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
        from .socials_adapter import SocialsChartService
        from .socials_panels import SocialsPanelService
        from .neostudio_adapter import NeoStudioSceneService
        from .submediant_adapter import SubmediantDiagramService
        from .scene_service import SceneService, SceneLimits
        from .render_session import RenderSession, RenderCacheOptions
        self.register(RenderSession, self.get_render_session_class())
        self.register(RenderCacheOptions, self.get_render_cache_options, singleton=True)
        self.register(SceneService, self.get_scene_service_class())
        self.register(SceneLimits, self.get_scene_limits, singleton=True)
        self.register(SocialsChartService, self.get_socials_service_class())
        self.register(SocialsPanelService, self.get_socials_panel_service_class())
        self.register(NeoStudioSceneService, self.get_neostudio_service_class())
        self.register(SubmediantDiagramService, self.get_submediant_service_class())
        self.register(GraphLayout, self.get_graph_layout_class())
        self.register(GraphOptions, self.get_graph_options, singleton=True)
        self.register(ConnectionSkin, self.get_connection_skin, singleton=True)
        self.register(SchematicSymbols, self.get_schematic_symbols_class(), singleton=True)
        self.register(TextLayout, self.get_text_layout_class(), singleton=True)
        self.register(FontProvider, self.get_font_provider_class(), singleton=True)
        self.register(WidgetSkin, self.get_widget_skin, singleton=True)
        from .figure_composer import FigureComposer
        from .rendering_service import RenderingService
        self.register(FigureComposer, self.get_figure_composer_class())
        self.register(RenderingService, self.get_rendering_service_class())
        self.register(FigureService, FigureService)
        self.register(Skin, self.get_skin, singleton=True)
        self.register(Renderer, self.get_renderer_class(), singleton=True)
        self.register(ChartLayout, self.get_layout_class())
        self.register(ChartService, ChartService)


class PillowChartConfig(ChartConfig):
    """PNG composition root using the same chart layout as SVG.

    Install the pillow extra before using this class. Pass the class as
    config=PillowChartConfig to render(). Subclass its inherited styling hooks
    for custom PNG skins. get_pillow_options() supplies renderer-owned rasterisation
    settings. PNG output may contain transparency; the filename does not select it.

    >>> from unchartable import Chart, Series, PillowChartConfig, render
    >>> image = render(Chart(('A',), (Series('Count',(2,)),)), config=PillowChartConfig)
    >>> image.media_type
    'image/png'
    >>> image.data[:8] == bytes((137,80,78,71,13,10,26,10))
    True
    """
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
    """Create a reusable Cartesian chart service using a fresh local injector.

    Parameters
    ----------
    config : type[ChartConfig]
        Composition-root class; defaults to SVG. PillowChartConfig selects PNG.
        Subclass Config hooks to replace fonts, layout or renderer implementations.

    Returns
    -------
    ChartService
        Call render(chart) for bytes or layout(chart) for the resolved Scene.
        This service accepts Chart, not radial or other Component objects.
        Use create_figure_service() for Figure or render() for either kind.

    >>> from unchartable import Chart, Series, create_chart_service
    >>> service = create_chart_service()
    >>> service.render(Chart(('A',), (Series('Count', (3,)),))).media_type
    'image/svg+xml'
    """
    return get_injector(config).inject(ChartService)


def create_figure_service(config=ChartConfig) -> FigureService:
    """Create a reusable figure service with a fresh local dependency injector.

    Parameters
    ----------
    config : type[ChartConfig]
        Config class supplying renderer, widget skin, fonts and graph layout.
        Defaults to SVG. Use PillowChartConfig for PNG.

    Returns
    -------
    FigureService
        Reuse this service for multiple figures with the same configuration.
        Use render() for a single chart without explicit service management.

    >>> from unchartable import create_figure_service, Figure, PieChart
    >>> service = create_figure_service()
    >>> service.render(Figure(PieChart(('A', 'B'), (2, 3)))).media_type
    'image/svg+xml'
    """
    return get_injector(config).inject(FigureService)


def create_scene_service(config=ChartConfig):
    """Create a reusable validated scene service through Config hooks.

    config defaults to ChartConfig (SVG); PillowChartConfig enables PNG and RGBA.
    Override get_scene_limits() or get_scene_service_class() on a Config subclass.
    The service writes no files and does not evaluate application events.

    >>> from unchartable import create_scene_service, Scene
    >>> create_scene_service().layout(Scene(20, 20, ())).width
    20
    """
    from .scene_service import SceneService
    return get_injector(config).inject(SceneService)


def create_render_session(config=ChartConfig):
    """Create caller-owned reusable services and bounded layout caches via pyiv.

    config defaults to SVG; use PillowChartConfig for PNG and raw RGBA. Override
    get_render_session_class() and get_render_cache_options() on a Config subclass.
    Models remain injector-independent and no process-global injector is created.

    >>> from unchartable import create_render_session
    >>> create_render_session().cache_info()['layouts']
    0
    """
    from .render_session import RenderSession
    return get_injector(config).inject(RenderSession)


def create_figure_composer(config=ChartConfig):
    """Create native caption/compact composition through local pyiv bindings.

    config defaults to SVG; PillowChartConfig selects PNG. Override
    get_figure_composer_class() for a custom policy without changing adapters.
    The returned FigureComposer accepts native models and CompositionOptions.

    >>> from unchartable import create_figure_composer, FigureComposer
    >>> isinstance(create_figure_composer(), FigureComposer)
    True
    """
    from .figure_composer import FigureComposer
    return get_injector(config).inject(FigureComposer)
