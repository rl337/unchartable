"""Measured text/image composition, grids and reusable vector illustrations."""
from dataclasses import dataclass
import math
import re
import struct
from .components import Row, Column, label
from .scene import Group, Image, Path, Text


@dataclass(frozen=True)
class Grid:
    children: tuple
    columns: int = 2
    gap: int = 16

    def __post_init__(self):
        object.__setattr__(self, 'children', tuple(self.children))
        if not self.children or type(self.columns) is not int or self.columns < 1:
            raise ValueError('Grid needs children and a positive column count')
        if type(self.gap) is not int or self.gap < 0:
            raise ValueError('Grid gap must be nonnegative')

    def arrange(self, context, width, height):
        rows = math.ceil(len(self.children)/self.columns)
        usable_w = width-self.gap*(self.columns-1)
        usable_h = height-self.gap*(rows-1)
        if usable_w < self.columns or usable_h < rows:
            raise ValueError('Grid viewport is too small')
        items = []
        for i, child in enumerate(self.children):
            row, col = divmod(i, self.columns)
            x0, x1 = col*usable_w//self.columns, (col+1)*usable_w//self.columns
            y0, y1 = row*usable_h//rows, (row+1)*usable_h//rows
            w, h = x1-x0, y1-y0
            items.append(Group(child.arrange(context, w, h), x0+col*self.gap, y0+row*self.gap, (0, 0, w, h)))
        return tuple(items)


@dataclass(frozen=True)
class MeasuredColumn:
    """Each child supplies measure(context, width) -> preferred (width, height)."""
    children: tuple
    gap: int = 12

    def __post_init__(self):
        object.__setattr__(self, 'children', tuple(self.children))
        if not self.children or type(self.gap) is not int or self.gap < 0:
            raise ValueError('MeasuredColumn needs children and a nonnegative gap')

    def measure(self, context, width):
        sizes = [child.measure(context, width) for child in self.children]
        return width, sum(h for _, h in sizes)+self.gap*(len(sizes)-1)

    def arrange(self, context, width, height):
        if self.measure(context, width)[1] > height:
            raise ValueError('Measured contents need a taller viewport')
        result = []; y = 0
        for child in self.children:
            _, h = child.measure(context, width)
            result.append(Group(child.arrange(context, width, h), 0, y, (0, 0, width, h)))
            y += h+self.gap
        return tuple(result)


@dataclass(frozen=True)
class Sized:
    """Give any component a preferred height for measured composition."""
    content: object
    height: int

    def __post_init__(self):
        if type(self.height) is not int or self.height <= 0:
            raise ValueError('Preferred height must be a positive integer')

    def measure(self, context, width):
        return width, self.height

    def arrange(self, context, width, height):
        return self.content.arrange(context, width, height)


@dataclass(frozen=True)
class Span:
    text: str
    color: str | None = None
    size: int = 16
    family: str = 'sans-serif'

    def __post_init__(self):
        for part in self.text.split('\n'):
            label(part)
        if type(self.size) is not int or not 8 <= self.size <= 72:
            raise ValueError('Span size must be 8–72')
        if self.family not in ('sans-serif', 'monospace'):
            raise ValueError('Span family must be sans-serif or monospace')
        if self.color is not None:
            from .scene import Skin
            Skin(text=self.color)


@dataclass(frozen=True)
class RichText:
    """Word wrapping with explicit newlines and per-span size, colour and family."""
    spans: tuple[Span, ...]
    line_gap: int = 8

    def __post_init__(self):
        object.__setattr__(self, 'spans', tuple(self.spans))
        if type(self.line_gap) is not int or self.line_gap < 0:
            raise ValueError('Line gap must be nonnegative')

    def _layout(self, context, width):
        items = []; x = y = 0; line_height = 16
        for span in self.spans:
            for token in re.findall(r'\n|[^\S\n]+|[^\s]+', span.text):
                if token == '\n':
                    y += line_height+self.line_gap; x = 0; line_height = span.size
                    continue
                token_width = context.renderer.measure_text(token, span.size, span.family)
                if token_width > width and not token.isspace():
                    raise ValueError('Rich-text word does not fit viewport')
                if x+token_width > width:
                    y += line_height+self.line_gap; x = 0; line_height = span.size
                if x == 0 and token.isspace():
                    continue
                items.append(Text(x, y, token, span.color or context.skin.ink, span.size, family=span.family))
                x += token_width; line_height = max(line_height, span.size)
        return tuple(items), (y+line_height+self.line_gap if self.spans else 0)

    def measure(self, context, width):
        return width, self._layout(context, width)[1]

    def arrange(self, context, width, height):
        items, needed = self._layout(context, width)
        if needed > height:
            raise ValueError('Rich text needs a taller viewport')
        return items


@dataclass(frozen=True)
class ImageView:
    data: bytes
    fit: str = 'contain'

    def __post_init__(self):
        Image(0, 0, 1, 1, self.data)
        if self.fit not in ('contain', 'cover', 'stretch'):
            raise ValueError('Image fit must be contain, cover or stretch')
        if min(struct.unpack('>II', self.data[16:24])) <= 0:
            raise ValueError('PNG dimensions must be positive')

    def measure(self, context, width):
        w, h = struct.unpack('>II', self.data[16:24])
        return width, math.ceil(width*h/w)

    def arrange(self, context, width, height):
        w, h = struct.unpack('>II', self.data[16:24])
        if self.fit == 'stretch':
            w, h = width, height
        else:
            scale = (min if self.fit == 'contain' else max)(width/w, height/h)
            w, h = w*scale, h*scale
        return (Group((Image((width-w)/2, (height-h)/2, w, h, self.data),), clip=(0, 0, width, height)),)


@dataclass(frozen=True)
class PathView:
    paths: tuple[Path, ...]
    view_width: float
    view_height: float

    def __post_init__(self):
        from .chart_model import finite_number
        object.__setattr__(self, 'paths', tuple(self.paths))
        for value in (self.view_width, self.view_height):
            finite_number(value)
            if value <= 0:
                raise ValueError('Path viewport must be positive')

    def measure(self, context, width):
        return width, math.ceil(width*self.view_height/self.view_width)

    def arrange(self, context, width, height):
        scale = min(width/self.view_width, height/self.view_height)
        x, y = (width-self.view_width*scale)/2, (height-self.view_height*scale)/2
        paths = tuple(Path(tuple((c[0], *(v*scale+(x if i%2 == 0 else y) for i, v in enumerate(c[1:]))) for c in path.commands), path.fill, path.stroke, path.width*scale) for path in self.paths)
        return (Group(paths, clip=(0, 0, width, height)),)
