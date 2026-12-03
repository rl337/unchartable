"""Content-sized seven-segment displays using ordinary scene primitives."""
from dataclasses import dataclass
from .chart_model import finite_number
from .components import label
from .scene import Rectangle, Circle, Text, Skin

SEGMENTS = {'0':'abcdef', '1':'bc', '2':'abdeg', '3':'abcdg', '4':'bcfg',
            '5':'acdfg', '6':'acdefg', '7':'abc', '8':'abcdefg', '9':'abcdfg',
            '-':'g', '+':'g', ' ':'', ':':'', '.':''}


@dataclass(frozen=True)
class SevenSegmentDisplay:
    """Draw digits, signs, colon and decimal point at their intrinsic size.

    text contains 1–64 supported characters; suffix is separately shaped text.
    digit_height defaults to 80, thickness to 6 and spacing to 8 scene units.
    lit/unlit accept hex RGB/RGBA and default to skin accent/grid.
    unlit=None still selects the grid; hide_inactive=True omits inactive segments.
    measure(context) returns content bounds; arrange never stretches the display.
    Invalid characters or insufficient viewport space raise ValueError.

    >>> from unchartable import SevenSegmentDisplay, render
    >>> render(SevenSegmentDisplay('5:59', suffix='AM')).media_type
    'image/svg+xml'
    """
    text: str
    suffix: str = ''
    digit_height: float = 80
    thickness: float = 6
    spacing: float = 8
    lit: str | None = None
    unlit: str | None = None
    hide_inactive: bool = False

    def __post_init__(self):
        label(self.text); label(self.suffix)
        if not 1 <= len(self.text) <= 64 or any(c not in SEGMENTS for c in self.text):
            raise ValueError('Display supports digits, space, +, -, colon and decimal point')
        for v in (self.digit_height,self.thickness,self.spacing): finite_number(v)
        if self.digit_height < 12 or not 0 < self.thickness <= self.digit_height/8 or self.spacing < 0:
            raise ValueError('Display height >=12, thickness in (0,height/8], spacing >=0 required')
        from .paint import validate_paint
        for value in (self.lit,self.unlit):
            if value is not None: validate_paint(value)
        if type(self.hide_inactive) is not bool: raise ValueError('hide_inactive must be boolean')

    def _width(self, char):
        return self.thickness*2 if char in ':.' else self.digit_height*.55

    def measure(self, context):
        width=sum(self._width(c) for c in self.text)+self.spacing*(len(self.text)-1)
        if self.suffix:
            width+=self.spacing+context.renderer.measure_text(self.suffix,self.digit_height*.3)
        return width,self.digit_height

    def arrange(self, context, width, height):
        needed,h=self.measure(context)
        if needed>width or h>height: raise ValueError(f'Display requires at least {needed:g} by {h:g} units')
        on=self.lit or context.skin.accent; off=self.unlit or context.skin.chart_skin().grid
        t=self.thickness; items=[]; x=0
        for char in self.text:
            w=self._width(char)
            if char==':':
                items.extend(Circle(x+w/2,y,t/2,on) for y in (h*.32,h*.68))
            elif char=='.': items.append(Circle(x+w/2,h-t/2,t/2,on))
            else:
                segments={'a':(x+t,0,w-2*t,t),'b':(x+w-t,t,t,h/2-1.5*t),
                          'c':(x+w-t,h/2+t/2,t,h/2-1.5*t),'d':(x+t,h-t,w-2*t,t),
                          'e':(x,h/2+t/2,t,h/2-1.5*t),'f':(x,t,t,h/2-1.5*t),
                          'g':(x+t,h/2-t/2,w-2*t,t)}
                items.extend(Rectangle(*box,on if key in SEGMENTS[char] else off,radius=t/3) for key,box in segments.items() if not self.hide_inactive or key in SEGMENTS[char])
                if char=='+': items.append(Rectangle(x+w/2-t/2,h*.3,t,h*.4,on,radius=t/3))
            x+=w+self.spacing
        if self.suffix: items.append(Text(x,h*.6,self.suffix,on,h*.3))
        return tuple(items)
