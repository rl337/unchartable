"""Composable static figures. These widgets describe appearance, not an OS runtime."""
from dataclasses import dataclass, replace
from typing import Protocol
from .chart_model import Chart
from .chart_layout import ChartLayout
from .renderers.base import Renderer
from .scene import Group, Rectangle, Text
from .widget_skin import WidgetSkin
from .skin_pack.model import SkinPack
from .skin_pack.instantiate import (
    chrome_content_inset,
    chrome_min_size,
    instantiate_chrome_button,
    instantiate_chrome_window,
)


@dataclass(frozen=True)
class LayoutContext:
    renderer: Renderer
    charts: ChartLayout
    skin: WidgetSkin
    graphs: object = None
    composer: object = None
    skin_pack: SkinPack | None = None


class Component(Protocol):
    """Structural protocol for custom figure content.

    Parameters and behaviour
    ------------------------
    Implement arrange(context, width, height) returning local scene primitives.
    width/height are the allocated viewport in scene units. context supplies
    renderer measurements, chart layout, widget skin and graph layout. Components
    should not construct injectors or encode output; FigureService handles that.

    Examples
    --------
    >>> from unchartable import Component
    >>> callable(Component.arrange)
    True
    """
    def arrange(self, context: LayoutContext, width: int, height: int) -> tuple:
        """Produce local scene geometry inside the supplied viewport."""


def label(value):
    if not isinstance(value, str) or any(ord(c)<32 or 0xd800<=ord(c)<=0xdfff or ord(c) in (0xfffe,0xffff) for c in value):
        raise ValueError('Widget labels must be single-line valid Unicode')


@dataclass(frozen=True)
class Figure:
    """A canvas containing one chart component or a composed component tree.

    Parameters
    ----------
    content : Component
        PieChart, Heatmap, DirectedGraph, Grid, Window or another component with
        arrange(). Wrap a Cartesian Chart in ChartView when embedding it here.
    width, height : int, defaults 1280, 800
        Canvas dimensions in scene units, each 64–4096. Child charts may require
        larger minimum viewports than the outer Figure.
    background : str or None, default None
        RGB or RGBA hex background, or transparent canvas. Components may draw their
        own opaque surfaces even when the outer canvas is transparent.
    padding : int, default 24
        Nonnegative inset on every side, less than half the smaller dimension.

    Raises
    ------
    ValueError
        Invalid dimensions, background or padding. Layout errors are raised at
        render time if the child content cannot fit.


    Examples
    --------
    >>> from unchartable import Figure, PieChart, render
    >>> chart = Figure(PieChart(('A', 'B'), (2, 3)), width=800, height=500, background='#ffffff')
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    """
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
            from .paint import validate_paint
            validate_paint(self.background)


@dataclass(frozen=True)
class ChartView:
    """Embed a Cartesian Chart in a Figure, Grid, Window or other layout.

    Parameters
    ----------
    chart : Chart
        Data and presentation policy. Its width/height are replaced by the
        allocated viewport during layout; text and axes are measured again.
        The viewport must satisfy Chart's 320-unit minimum dimensions.


    Examples
    --------
    >>> from unchartable import ChartView, Chart, Series, render
    >>> chart = ChartView(Chart(('A', 'B'), (Series('Count', (2, 3)),)))
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    """
    chart: Chart

    def arrange(self, context, width, height):
        # Re-layout at the actual viewport size, never stretch chart pixels.
        return context.charts.build(replace(self.chart, width=width, height=height)).items


@dataclass(frozen=True)
class Window:
    """Draw static window chrome around one component; no interactive OS state.

    Parameters
    ----------
    title : str
        Single-line title. Layout rejects titles that do not fit the title bar.
    content : Component
        Inner chart/layout. Wrap Cartesian Chart values in ChartView.
        Chrome geometry comes from ``context.skin_pack`` (SVG Skin Pack v1).

    Raises
    ------
    ValueError
        Invalid title or a viewport too small for chrome and child content.


    Examples
    --------
    >>> from unchartable import Window, PieChart, render
    >>> chart = Window('Regional report', PieChart(('A','B'),(2,3)))
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    """
    title: str
    content: Component

    def __post_init__(self):
        label(self.title)

    def arrange(self, context, width, height):
        if context.skin_pack is None:
            raise ValueError('Window requires a loaded skin pack on LayoutContext')
        pack = context.skin_pack
        min_w, min_h = chrome_min_size(pack, 'window')
        if width < min_w or height < min_h:
            raise ValueError('Window viewport is too small for the skin pack minima')
        inset = chrome_content_inset(pack)
        left, right, top, bottom = inset['left'], inset['right'], inset['top'], inset['bottom']
        title_budget = max(width - left - right, 0)
        if context.renderer.measure_text(self.title, 16) > title_budget:
            raise ValueError('Window title does not fit; use a wider window or shorter title')
        w, h = width-left-right, height-top-bottom
        if min(w,h)<=0:
            raise ValueError('Window chrome leaves no content space')
        return (*instantiate_chrome_window(pack, self.title, width, height),
                Group(self.content.arrange(context,w,h),left,top,(0,0,w,h)))


@dataclass(frozen=True)
class PlacedWindow:
    """Position a static window on a Desktop canvas.

    Parameters and behaviour
    ------------------------
    window is a Window. x/y are nonnegative integer positions; width and height
    are positive integers. Pack minima are enforced at arrange() time via the
    skin pack. Desktop additionally requires y >= 30 to leave the menu bar
    clear and checks that the whole window fits. A child chart may need more
    space than the minimum chrome dimensions.

    Examples
    --------
    >>> from unchartable import PlacedWindow, Window, TextBlock
    >>> PlacedWindow(Window('Report', TextBlock('Ready')), 20, 50, 600, 400).width
    600
    """
    window: Window
    x: int
    y: int
    width: int
    height: int

    def __post_init__(self):
        if any(type(v) is not int for v in (self.x, self.y, self.width, self.height)) or self.x < 0 or self.y < 0 or self.width < 1 or self.height < 1:
            raise ValueError('Placed windows require nonnegative integer positions and positive dimensions')


@dataclass(frozen=True)
class Desktop:
    """A static collection of positioned windows, ordered back to front.

    Parameters and behaviour
    ------------------------
    windows is a sequence of PlacedWindow objects. menu_title defaults to
    Applications. The desktop draws a 30-unit menu bar and checks window bounds.
    It does not run applications or handle input. Out-of-bounds windows or labels
    that do not fit raise ValueError.

    Examples
    --------
    >>> from unchartable import Desktop, PlacedWindow, Window, TextBlock, render
    >>> render(Desktop((PlacedWindow(Window('Report', TextBlock('Ready')), 20, 50, 600, 400),))).media_type
    'image/svg+xml'
    """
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
    """Vertically arrange components using proportional height weights.

    Parameters and behaviour
    ------------------------
    children is a nonempty sequence of components. weights is a positive finite
    weight per child; empty uses equal weights. gap defaults to 16 nonnegative
    scene units. Each child receives a clipped viewport. Wrap Chart in ChartView.
    Invalid weights or inadequate child space raise ValueError.

    Examples
    --------
    >>> from unchartable import Column, TextBlock, render
    >>> render(Column((TextBlock('First'), TextBlock('Second')), weights=(1, 2))).media_type
    'image/svg+xml'
    """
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
    """A static, clipped monospaced terminal viewport.

    Parameters and behaviour
    ------------------------
    lines is a sequence of single-line strings. font_size defaults to 15 and must
    be 8–72. scroll_line is a zero-based starting row in [0, len(lines)]. Long
    rows are clipped rather than wrapped; visible row count follows viewport height.
    Colours come from WidgetSkin. This does not execute terminal commands.

    Examples
    --------
    >>> from unchartable import TerminalView, render
    >>> render(TerminalView(('Ready.', '2 observations loaded.'))).media_type
    'image/svg+xml'
    """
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
    """Horizontally arrange components using proportional width weights.

    Parameters and behaviour
    ------------------------
    children, weights and gap follow Column. weights divide available width,
    not height; gap defaults to 16. Each child receives full row height and its
    allocated width. Invalid weights or inadequate child space raise ValueError.

    Examples
    --------
    >>> from unchartable import Row, TextBlock, render
    >>> render(Row((TextBlock('Left'), TextBlock('Right')))).media_type
    'image/svg+xml'
    """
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
    """Word-wrapped text that measures its required height.

    Parameters and behaviour
    ------------------------
    text is a single-line string; words are wrapped at whitespace. font_size
    overrides the skin role size (8–72); without a pack the default is 16.
    role defaults to body and selects portable family, weight, style and leading. Text uses the widget ink colour. measure()
    returns preferred dimensions. Oversized words or insufficient height raise
    ValueError. For multiple styles or explicit newlines use RichText.

    Examples
    --------
    >>> from unchartable import TextBlock, render
    >>> render(TextBlock('A short explanatory caption.')).media_type
    'image/svg+xml'
    """
    text: str
    font_size: int | None = None
    role: str = "body"

    def __post_init__(self):
        label(self.text)
        from .skin_styles import TEXT_ROLES
        if self.role not in TEXT_ROLES:raise ValueError("Unknown text role")
        if self.font_size is not None and (type(self.font_size) is not int or not 8 <= self.font_size <= 72):
            raise ValueError('Text size must be between 8 and 72')

    def _spec(self, context):
        from .typography import role_spec
        spec=dict(role_spec(context.skin,self.role,16))
        if self.font_size is not None:spec['size']=self.font_size
        return spec

    def _step(self, context):
        spec=self._spec(context)
        return spec['size']*spec['line_height'] if getattr(context.skin,'resolved_styles',None) else spec['size']+8

    def measure(self, context, width):
        lines = self.arrange(context, width, float('inf'))
        return width, len(lines)*self._step(context)

    def arrange(self, context, width, height):
        from .typography import measure, text
        spec=self._spec(context)
        lines = []
        current = ''
        for word in self.text.split():
            if measure(context.renderer,word,spec) > width:
                raise ValueError('A word does not fit the text viewport')
            candidate = f'{current} {word}' if current else word
            if measure(context.renderer,candidate,spec) > width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        step = self._step(context)
        if len(lines)*step > height:
            raise ValueError('Text needs a taller viewport')
        styles=getattr(context.skin,'resolved_styles',None)
        ink=context.skin.ink
        if styles and self.role in ('source','caption'):
            from .skin_styles import readable
            ink=readable(styles['palette']['muted'],styles['palette']['canvas'])
        return tuple(text(0,i*step,line,ink,spec) for i,line in enumerate(lines))


@dataclass(frozen=True)
class Button:
    """A static button illustration, without event handling.

    Parameters and behaviour
    ------------------------
    text is a single-line label. enabled is a bool (default True), affecting
    colour but not interaction. Geometry comes from ``context.skin_pack``.
    Layout honours the pack button ``min_height`` and enough width for the
    measured label. Invalid labels, flags or insufficient space raise ValueError.

    Examples
    --------
    >>> from unchartable import Button, render
    >>> render(Button('Export')).media_type
    'image/svg+xml'
    """
    text: str
    enabled: bool = True

    def __post_init__(self):
        label(self.text)
        if type(self.enabled) is not bool:
            raise ValueError('Button enabled must be boolean')

    def arrange(self, context, width, height):
        if context.skin_pack is None:
            raise ValueError('Button requires a loaded skin pack on LayoutContext')
        min_w, min_h = chrome_min_size(context.skin_pack, 'button')
        if height < min_h or width < min_w or context.renderer.measure_text(self.text, 14)+24 > width:
            raise ValueError('Button label does not fit')
        return instantiate_chrome_button(context.skin_pack, self.text, width, height, enabled=self.enabled)
