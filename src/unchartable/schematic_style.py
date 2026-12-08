"""Skin-owned schematic paint tokens in logical scene pixels."""
from dataclasses import dataclass
import math
from .scene import Skin
from .connection_palette import ConnectionPalette


@dataclass(frozen=True)
class SchematicStyle:
    """Paint policy for diagram symbols, nodes and connections.

    Parameters and behaviour
    ------------------------
    foreground/background/border/accent are six-digit hex colours. stroke_width
    is 0.5–3.5, border_width 0.5–4, edge_width 0.5–5, and edge_outline_width 0.5–2
    scene units. edge_outline optionally enables an outline colour.
    connection_colors optionally supplies ConnectionPalette; otherwise colours
    are derived from the diagram colours. Invalid values raise ValueError.

    Examples
    --------
    >>> from unchartable import SchematicStyle
    >>> SchematicStyle(edge_width=1.8).line_scale
    1.0
    """
    foreground: str = '#253048'
    background: str = '#ffffff'
    border: str = '#dfe3ec'
    stroke_width: float = 1.8
    border_width: float = 1
    edge_width: float = 3
    edge_outline: str | None = None
    edge_outline_width: float = 1
    accent: str = '#4459b8'
    connection_colors: ConnectionPalette | None = None
    role_fills: dict | None = None
    typography: dict | None = None
    edge_colour: str | None = None
    corner_radius: float = 5
    separator: str | None = None
    label_background: str | None = None
    selection: str | None = None

    def __post_init__(self):
        Skin(background=self.background, text=self.foreground, grid=self.border)
        Skin(text=self.accent)
        if self.connection_colors is not None and not isinstance(self.connection_colors,ConnectionPalette):
            raise ValueError('connection_colors must be a ConnectionPalette')
        if self.edge_outline is not None:
            Skin(text=self.edge_outline)
        for name, upper in (('stroke_width', 3.5), ('border_width', 4), ('edge_width', 5), ('edge_outline_width', 2)):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not .5 <= value <= upper:
                raise ValueError(f'{name} must be between 0.5 and {upper} scene pixels')

    @property
    def line_scale(self):
        return self.edge_width / 1.8

    @property
    def connection_palette(self):
        return self.connection_colors or ConnectionPalette.from_style(self)
