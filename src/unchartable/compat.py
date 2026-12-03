"""Opt-in compatibility boundary for existing application-specific inputs.

New integrations should use Chart, Figure and render from unchartable. This
module retains converters and services for earlier caller data formats. The
historical top-level names remain aliases for backwards compatibility; they
are not the recommended general-purpose API. See the compatibility guide in
source documentation for the exact supported input contracts and limits.
"""
from .socials_adapter import SocialsChartService, socials_chart, socials_skin
from .socials_panels import SocialsPanelService, socials_panels
from .neostudio_adapter import NeoStudioSceneService
from .submediant_adapter import SubmediantDiagramService, submediant_skin
from .submediant_graph import component_graph, studio_graph

__all__ = [
    'SocialsChartService', 'socials_chart', 'socials_skin', 'SocialsPanelService',
    'socials_panels', 'NeoStudioSceneService', 'SubmediantDiagramService',
    'submediant_skin', 'component_graph', 'studio_graph',
]

from .socials_adapter import socials_diagram
__all__ += ['socials_diagram']
