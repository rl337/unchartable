"""Resolved pointers and carets; application state remains with the caller."""
from dataclasses import dataclass
from .chart_model import finite_number
from .scene import Polyline, Rectangle


def dimensions(*values):
    for value in values:
        finite_number(value)
        if value <= 0:
            raise ValueError('Indicator dimensions and scale must be positive')


@dataclass(frozen=True)
class ScreenPointer:
    """An arrow whose hotspot is its top-left tip, with explicit scene bounds.

    size is its unscaled height (default 32); scale must be positive. geometry()
    places the hotspot exactly at x/y and uses the supplied WidgetSkin. bounds()
    includes the one-unit scaled stroke. No movement or event logic is included.

    >>> from unchartable import ScreenPointer, render
    >>> render(ScreenPointer()).media_type
    'image/svg+xml'
    """
    size: float = 32
    scale: float = 1

    def __post_init__(self):
        dimensions(self.size, self.scale)

    @property
    def hotspot(self):
        return (0., 0.)

    def bounds(self, x=0, y=0):
        unit = self.size*self.scale/32
        return (x-unit, y-unit, 24*unit, 34*unit)

    def geometry(self, skin, x=0, y=0):
        unit = self.size*self.scale/32
        points = ((0,0),(22,21),(13,21),(18,31),(12,32),(7,22),(0,28))
        return (Polyline(tuple((x+a*unit,y+b*unit) for a,b in points), skin.ink,
                         2*unit, skin.accent, True),)

    def arrange(self, context, width, height):
        unit = self.size*self.scale/32
        if width < 24*unit or height < 34*unit:
            raise ValueError('Pointer bounds exceed the viewport')
        return self.geometry(context.skin, unit, unit)


@dataclass(frozen=True)
class ScreenCaret:
    """A text caret anchored at the top centre of its vertical stem.

    height (24), thickness (2) and scale (1) are positive scene units. bounds()
    returns x/y/width/height about that anchor. geometry() uses skin ink; callers
    supply already-resolved position and visibility, with no blinking behaviour.

    >>> from unchartable import ScreenCaret, render
    >>> render(ScreenCaret()).media_type
    'image/svg+xml'
    """
    height: float = 24
    thickness: float = 2
    scale: float = 1

    def __post_init__(self):
        dimensions(self.height, self.thickness, self.scale)
        if self.thickness > self.height:
            raise ValueError('Caret thickness must not exceed height')

    @property
    def hotspot(self):
        return (0., 0.)

    def bounds(self, x=0, y=0):
        return (x-self.thickness*self.scale/2, y, self.thickness*self.scale, self.height*self.scale)

    def geometry(self, skin, x=0, y=0):
        return (Rectangle(*self.bounds(x,y), skin.ink),)

    def arrange(self, context, width, height):
        if width < self.thickness*self.scale or height < self.height*self.scale:
            raise ValueError('Caret bounds exceed the viewport')
        return self.geometry(context.skin, self.thickness*self.scale/2)
