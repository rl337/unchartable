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
The recommended API is documented in docs/reference/public-api.md; legacy and
compatibility exports are retained but are not a claim of 1.0 stability.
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
from .submediant_graph import component_graph, studio_graph
__all__ += ['component_graph', 'studio_graph']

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
# Compatibility imports remain available; new integrations use the core models.
from .compat import (
    SocialsChartService, socials_chart, socials_skin, NeoStudioSceneService,
    SubmediantDiagramService, submediant_skin, SocialsPanelService, socials_panels,
)
__all__ += ['SocialsChartService', 'socials_chart', 'socials_skin',
            'NeoStudioSceneService', 'SubmediantDiagramService', 'submediant_skin',
            'SocialsPanelService', 'socials_panels']

from .chart_config import create_figure_service
from .render_api import render
from .renderers.base import RenderedChart
__all__ += ['render', 'create_figure_service', 'RenderedChart']

from .widget_skin import PaletteSkin, palette_skin
__all__ += ['PaletteSkin', 'palette_skin']
