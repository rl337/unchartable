"""Composable static figures. These widgets describe appearance, not an OS runtime."""
from dataclasses import dataclass, replace
from typing import Protocol
from .chart_model import Chart
from .chart_layout import ChartLayout
from .renderers.base import Renderer
from .scene import Group, Rectangle, Text
from .widget_skin import WidgetSkin


@dataclass(frozen=True)
class LayoutContext:
    renderer: Renderer
    charts: ChartLayout
    skin: WidgetSkin
    graphs: object = None


class Component(Protocol):
    def arrange(self, context: LayoutContext, width: int, height: int) -> tuple:
        """Produce local scene geometry inside the supplied viewport."""


def label(value):
    if not isinstance(value, str) or any(ord(c)<32 or 0xd800<=ord(c)<=0xdfff or ord(c) in (0xfffe,0xffff) for c in value):
        raise ValueError('Widget labels must be single-line valid Unicode')


@dataclass(frozen=True)
class Figure:
    content: Component
    width: int = 1280
    height: int = 800
    background: str | None = None
    padding: int = 24

    def __post_init__(self):
        if any(type(v) is not int or not 64<=v<=4096 for v in (self.width,self.height)):
            raise ValueError('Figure dimensions must be integers between 64 and 4096')
        if type(self.padding) is not int or not 0<=self.padding<min(self.width,self.height)/2:
            raise ValueError('Figure padding must leave a positive viewport')
        if self.background is not None:
            from .scene import Skin
            Skin(background=self.background)


@dataclass(frozen=True)
class ChartView:
    chart: Chart

    def arrange(self, context, width, height):
        # Re-layout at the actual viewport size, never stretch chart pixels.
        return context.charts.build(replace(self.chart, width=width, height=height)).items


@dataclass(frozen=True)
class Window:
    title: str
    content: Component

    def __post_init__(self):
        label(self.title)

    def arrange(self, context, width, height):
        skin = context.skin
        if width<220 or height<100:
            raise ValueError('Window viewport is too small')
        if context.renderer.measure_text(self.title,16)>width-190:
            raise ValueError('Window title does not fit; use a wider window or shorter title')
        p, top = skin.padding, skin.title_height+skin.padding
        w, h = width-2*p, height-top-p
        if min(w,h)<=0:
            raise ValueError('Window chrome leaves no content space')
        return (*skin.window_chrome(self.title,width,height), Group(self.content.arrange(context,w,h),p,top,(0,0,w,h)))


@dataclass(frozen=True)
class PlacedWindow:
    window: Window
    x: int
    y: int
    width: int
    height: int

    def __post_init__(self):
        if any(type(v) is not int for v in (self.x, self.y, self.width, self.height)) or self.x < 0 or self.y < 0 or self.width < 220 or self.height < 100:
            raise ValueError('Placed windows require nonnegative integer positions and usable dimensions')


@dataclass(frozen=True)
class Desktop:
    """Static desktop composition; tuple order is back to front."""
    windows: tuple[PlacedWindow, ...]
    menu_title: str = 'Applications'

    def __post_init__(self):
        object.__setattr__(self, 'windows', tuple(self.windows))
        label(self.menu_title)

    def arrange(self, context, width, height):
        skin = context.skin
        if width < 240 or height < 140 or context.renderer.measure_text(self.menu_title, 14) > width-24:
            raise ValueError('Desktop viewport or menu title does not fit')
        items = [Rectangle(0, 0, width, height, skin.accent), Rectangle(0, 0, width, 30, skin.surface),
                 Text(12, 7, self.menu_title, skin.ink, 14)]
        for placed in self.windows:
            if placed.x + placed.width > width or placed.y < 30 or placed.y + placed.height > height:
                raise ValueError('Window lies outside the desktop viewport or overlaps the menu bar')
            items.append(Group(placed.window.arrange(context, placed.width, placed.height),
                               placed.x, placed.y, (0, 0, placed.width, placed.height)))
        return tuple(items)


@dataclass(frozen=True)
class Column:
    children: tuple[Component, ...]
    weights: tuple[float, ...] = ()
    gap: int = 16

    def __post_init__(self):
        import math
        object.__setattr__(self,'children',tuple(self.children))
        object.__setattr__(self,'weights',tuple(self.weights) or (1.,)*len(self.children))
        if not self.children or len(self.weights)!=len(self.children) or any(not math.isfinite(v) or v<=0 for v in self.weights) or not math.isfinite(sum(self.weights)):
            raise ValueError('Column requires children and matching finite positive weights')
        if type(self.gap) is not int or self.gap<0:
            raise ValueError('Column gap must be a nonnegative integer')

    def arrange(self, context, width, height):
        available=height-self.gap*(len(self.children)-1)
        if available<len(self.children):
            raise ValueError('Column has insufficient height')
        items=[]; y=0; used=0
        for i,(child,weight) in enumerate(zip(self.children,self.weights)):
            h=available-used if i==len(self.children)-1 else int(available*weight/sum(self.weights))
            if h<1:raise ValueError('Column child has no height')
            items.append(Group(child.arrange(context,width,h),0,y,(0,0,width,h)))
            used+=h;y+=h+self.gap
        return tuple(items)


@dataclass(frozen=True)
class TerminalView:
    lines: tuple[str, ...]
    font_size: int = 15
    scroll_line: int = 0

    def __post_init__(self):
        object.__setattr__(self,'lines',tuple(self.lines))
        for line in self.lines:label(line)
        if type(self.font_size) is not int or not 8<=self.font_size<=72:
            raise ValueError('Terminal font size must be between 8 and 72')
        if type(self.scroll_line) is not int or not 0<=self.scroll_line<=len(self.lines):
            raise ValueError('Invalid terminal scroll position')

    def arrange(self, context, width, height):
        # Explicit viewport scroll; long rows are clipped, not wrapped or rescaled.
        items=[Rectangle(0,0,width,height,context.skin.terminal_background,radius=5)]
        line_height=self.font_size+7
        count=max(0,(height-24)//line_height)
        for i,line in enumerate(self.lines[self.scroll_line:self.scroll_line+count]):
            items.append(Text(14,12+i*line_height,line,context.skin.terminal_text,self.font_size, family='monospace'))
        return (Group(tuple(items),clip=(0,0,width,height)),)


@dataclass(frozen=True)
class Row(Column):
    """Horizontal weighted composition with local clipped child viewports."""
    def arrange(self, context, width, height):
        available = width - self.gap * (len(self.children)-1)
        if available < len(self.children):
            raise ValueError('Row has insufficient width')
        items = []
        used = x = 0
        for i, (child, weight) in enumerate(zip(self.children, self.weights)):
            w = available-used if i == len(self.children)-1 else int(available*weight/sum(self.weights))
            if w < 1:
                raise ValueError('Row child has no width')
            items.append(Group(child.arrange(context, w, height), x, 0, (0, 0, w, height)))
            used += w
            x += w+self.gap
        return tuple(items)


@dataclass(frozen=True)
class TextBlock:
    text: str
    font_size: int = 16

    def __post_init__(self):
        label(self.text)
        if type(self.font_size) is not int or not 8 <= self.font_size <= 72:
            raise ValueError('Text size must be between 8 and 72')

    def measure(self, context, width):
        lines = self.arrange(context, width, float('inf'))
        return width, len(lines)*(self.font_size+8)

    def arrange(self, context, width, height):
        lines = []
        current = ''
        for word in self.text.split():
            if context.renderer.measure_text(word, self.font_size) > width:
                raise ValueError('A word does not fit the text viewport')
            candidate = f'{current} {word}' if current else word
            if context.renderer.measure_text(candidate, self.font_size) > width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        step = self.font_size+8
        if len(lines)*step > height:
            raise ValueError('Text needs a taller viewport')
        return tuple(Text(0, i*step, line, context.skin.ink, self.font_size) for i,line in enumerate(lines))


@dataclass(frozen=True)
class Button:
    text: str
    enabled: bool = True

    def __post_init__(self):
        label(self.text)
        if type(self.enabled) is not bool:
            raise ValueError('Button enabled must be boolean')

    def arrange(self, context, width, height):
        if height < 32 or context.renderer.measure_text(self.text, 14)+24 > width:
            raise ValueError('Button label does not fit')
        return context.skin.button(self.text, width, height, self.enabled)
