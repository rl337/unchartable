"""Consumer-facing Submediant rendering without loading or running audio code."""
from .figure_service import FigureService
from .components import Figure
from .submediant_graph import studio_graph, component_graph
from .widget_skin import PaletteSkin
from .scene import Skin


def submediant_skin(palette):
    """Map a Submediant ExcerptPalette to shared chart/widget/connection colours."""
    colors = tuple(palette.source_colors)
    skin = Skin(palette.background, palette.ink, palette.edge, colors)
    return PaletteSkin(surface=palette.panel, ink=palette.ink,
                       accent=colors[0], terminal_background=palette.background,
                       terminal_text=palette.ink, palette=skin)


class SubmediantDiagramService:
    """Small replacement boundary for static studio/component routing exports.

    The injected FigureService owns the renderer and skin. No imports of
    Submediant, audio execution, retained observations or video encoding occur.
    """
    def __init__(self, figures: FigureService):
        self.figures = figures

    def studio(self, definition, *, width=1900, height=1450, **adapter_options):
        return self.figures.render(Figure(studio_graph(definition, **adapter_options), width, height))

    def component(self, definition, *, width=1280, height=800, **adapter_options):
        return self.figures.render(Figure(component_graph(definition, **adapter_options), width, height))
