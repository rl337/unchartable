"""Create renderer-independent charts, diagrams and composed figures in Python.

Start with render(value), which accepts a Cartesian Chart, a chart Component
(such as Heatmap or PieChart), or an explicit Figure. The returned RenderedChart
contains image bytes and a media type; save those bytes with pathlib.
SVG is the default. PNG uses config=PillowChartConfig and the pillow extra.
Use help(Chart), help(Heatmap), etc. for parameters and executable examples.

>>> from unchartable import Chart, Series, render
>>> image = render(Chart(('Jan', 'Feb'), (Series('Orders', (12, 18)),)))
>>> image.media_type
'image/svg+xml'

Config subclasses and create_chart_service()/create_figure_service() expose
advanced styling, renderer replacement and reusable locally injected services.
The recommended API is documented in docs/reference/public-api.md; the pre-1.0 API is not a claim of 1.0 stability.
"""
from .chart_model import Chart, Series, ChartKind, BarMode
from .chart_service import ChartService
from .chart_config import ChartConfig, PillowChartConfig, create_chart_service
from .scene import Skin

__all__ = ['Chart', 'Series', 'ChartKind', 'BarMode', 'ChartService', 'ChartConfig', 'PillowChartConfig', 'create_chart_service', 'Skin']

from .components import Figure, Window, ChartView, TerminalView, Column, Component
from .figure_service import FigureService
from .widget_skin import WidgetSkin, AquaSkin

__all__ += ['Figure', 'Window', 'ChartView', 'TerminalView', 'Column', 'Component', 'FigureService', 'WidgetSkin', 'AquaSkin']

from .components import Row, TextBlock, Button, Desktop, PlacedWindow
__all__ += ['Row', 'TextBlock', 'Button', 'Desktop', 'PlacedWindow']

from .chart_axes import Axis, Scale, Annotation
from .scientific_charts import PanelChart, Heatmap, ColorScale, waveform, spectrum, density
from .radial_charts import PieChart, DoughnutChart, RingChart
from .composition_layout import Grid, MeasuredColumn, Sized, RichText, Span, ImageView, PathView
from .scene import Path
__all__ += ['Axis', 'Scale', 'Annotation', 'PanelChart', 'Heatmap', 'ColorScale',
            'waveform', 'spectrum', 'density', 'PieChart', 'DoughnutChart', 'RingChart',
            'Grid', 'MeasuredColumn', 'Sized', 'RichText', 'Span', 'ImageView', 'PathView', 'Path']

from .directed_graph import DirectedGraph, GraphNode, GraphPort, GraphEdge, ConnectionStyle
from .graph_layout import GraphLayout, GraphOptions
from .schematic_symbols import SchematicSymbols
__all__ += ['DirectedGraph', 'GraphNode', 'GraphPort', 'GraphEdge', 'ConnectionStyle',
            'GraphLayout', 'GraphOptions', 'SchematicSymbols']

from .schematic_style import SchematicStyle
__all__ += ['SchematicStyle']
from .audio_displays import LevelMeter, dbfs
__all__ += ['LevelMeter', 'dbfs']
from .connection_skin import ConnectionSkin, FuseConnectionSkin, QuarterInchCableSkin
__all__ += ['ConnectionSkin', 'FuseConnectionSkin', 'QuarterInchCableSkin']
from .node_shapes import NodeShape, BombNodeShape
__all__ += ['NodeShape', 'BombNodeShape']
from .connection_palette import ConnectionPalette
__all__ += ['ConnectionPalette']
from .chart_config import create_figure_service
from .render_api import render
from .renderers.base import RenderedChart
__all__ += ['render', 'create_figure_service', 'RenderedChart']

from .widget_skin import PaletteSkin, palette_skin
__all__ += ['PaletteSkin', 'palette_skin']

from .skin_pack import (
    SkinPack, SkinPackConfig, SkinPackError, PackManifest,
    validate_skin_pack, load_skin_pack, bake_svg_skin_pack,
)
__all__ += [
    'SkinPack', 'SkinPackConfig', 'SkinPackError', 'PackManifest',
    'validate_skin_pack', 'load_skin_pack', 'bake_svg_skin_pack',
]

from .scene import Scene, Text, Group, Rectangle, Circle, Polyline, Image as SceneImage
from .scene_service import SceneService, SceneLimits
from .chart_config import create_scene_service
from .text_layout import TextRun, TextLayout
from .font_provider import FontProvider
__all__ += ['Scene', 'Text', 'Group', 'Rectangle', 'Circle', 'Polyline', 'SceneImage',
            'SceneService', 'SceneLimits', 'create_scene_service', 'TextRun', 'TextLayout', 'FontProvider']

from .radial_charts import CategoryShareRings
__all__ += ['CategoryShareRings']

from .figure_annotations import FigureAnnotation, AnnotatedFigure
from .gaussian_density import GaussianScatter, gaussian_grid
__all__ += ['FigureAnnotation', 'AnnotatedFigure', 'GaussianScatter', 'gaussian_grid']

from .digital_display import SevenSegmentDisplay
from .screen_indicators import ScreenPointer, ScreenCaret
from .code_figure import CodeFigure, TokenSpan, syntax_spans

from .typed_diagram import TypedDiagram, DiagramNode, DiagramEdge, DiagramGroup, DiagramRegion
__all__ += ['SevenSegmentDisplay','ScreenPointer','ScreenCaret','CodeFigure','TokenSpan','syntax_spans',
            'TypedDiagram','DiagramNode','DiagramEdge','DiagramGroup','DiagramRegion']

from .render_session import RenderSession, RenderCacheOptions
from .chart_config import create_render_session
__all__ += ['RenderSession','RenderCacheOptions','create_render_session']

from .resolved_scene import ResolvedSceneService
__all__ += ['ResolvedSceneService']

from .figure_composer import CompositionOptions, FigureComposer
from .chart_config import create_figure_composer
from .rendering_service import RenderingService
__all__ += ['CompositionOptions','FigureComposer','create_figure_composer','RenderingService']

from .scientific_panels import ScientificPanels, ScientificPanel, PanelSeries, PanelScale, PanelMarker
__all__ += ['ScientificPanels','ScientificPanel','PanelSeries','PanelScale','PanelMarker']

from .compact_observations import CompactWaveform, CompactSpectrum, CompactMeter
__all__ += ['CompactWaveform','CompactSpectrum','CompactMeter']
from .graph_layout import GraphPlan
__all__ += ['GraphPlan']

from .schematic_symbols import SymbolMetadata
__all__ += ['SymbolMetadata']

from .skin_pack.full_bake import bake_desktop_skin_pack

from .skin_widgets import SkinSymbol, NumericValue, NumericWidget

from .skin_widgets import ChoiceValue, SkinControl, SkinPanel

from .skin_pack.distribution import browser_loader_root, export_skin_pack
__all__ += ['bake_desktop_skin_pack','SkinSymbol','NumericValue','NumericWidget','ChoiceValue','SkinControl','SkinPanel','browser_loader_root','export_skin_pack']

from .skin_pack.registry import SkinRegistry, SkinSource
from .skin_pack.distribution import export_skin_library, skin_pack_palette

__all__ += ['SkinRegistry', 'SkinSource', 'export_skin_library', 'skin_pack_palette']
