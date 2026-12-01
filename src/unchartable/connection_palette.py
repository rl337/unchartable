"""Semantic connection colours shared by decorative line skins."""
from dataclasses import dataclass
from .scene import Skin


def blend(a,b,fraction):
    return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-fraction)+int(b[i:i+2],16)*fraction):02x}' for i in (1,3,5))


@dataclass(frozen=True)
class ConnectionPalette:
    """Explicit coordinated colour tokens for decorative connections.

    Parameters and behaviour
    ------------------------
    cord, outline, burned, flame, core, cable, highlight, metal and marker are
    required six-digit hex colours. Use from_style(SchematicStyle) to derive a
    complete palette, or pass one through SchematicStyle.connection_colors.
    Invalid colours raise ValueError. These tokens affect appearance, not edges.

    Examples
    --------
    >>> from unchartable import ConnectionPalette, SchematicStyle
    >>> ConnectionPalette.from_style(SchematicStyle()).cable
    '#4459b8'
    """
    cord: str
    outline: str
    burned: str
    flame: str
    core: str
    cable: str
    highlight: str
    metal: str
    marker: str

    def __post_init__(self):
        Skin(colors=tuple(vars(self).values()))

    @classmethod
    def from_style(cls,paint):
        light=blend(paint.accent,paint.background,.7)
        return cls(blend(paint.accent,paint.background,.35),paint.foreground,
                   blend(paint.foreground,paint.background,.2),paint.accent,light,
                   paint.accent,light,blend(paint.foreground,paint.background,.65),paint.background)
