"""Immutable drawing geometry shared by all output backends."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Rectangle:
    x: float
    y: float
    width: float
    height: float
    fill: str
    role: str = ''
    radius: float = 0


@dataclass(frozen=True)
class Polyline:
    points: tuple[tuple[float, float], ...]
    stroke: str
    width: float = 2
    fill: str | None = None
    closed: bool = False
    role: str = ''


@dataclass(frozen=True)
class Circle:
    x: float
    y: float
    radius: float
    fill: str


@dataclass(frozen=True)
class Text:
    x: float
    y: float
    text: str
    fill: str
    size: int = 14
    anchor: str = 'start'
    family: str = 'sans-serif'


@dataclass(frozen=True)
class Group:
    children: tuple
    x: float = 0
    y: float = 0
    clip: tuple[float, float, float, float] | None = None
    opacity: float = 1

    def __post_init__(self):
        from .chart_model import finite_number
        finite_number(self.opacity)
        if not 0 <= self.opacity <= 1:
            raise ValueError('Group opacity must be from zero to one')


@dataclass(frozen=True)
class Scene:
    width: int
    height: int
    items: tuple[Rectangle | Polyline | Circle | Text | Group, ...]


@dataclass(frozen=True)
class Skin:
    """Colour tokens for chart surfaces, labels, grid lines and series.

    Parameters
    ----------
    background, text, grid : str
        Six-digit hex colours. Default is a white canvas with dark labels.
    colors : nonempty sequence[str]
        Series/segment palette; colours repeat when data outnumbers the palette.
        All colours must be six-digit hex strings, not CSS names or alpha values.

    Use ChartConfig.get_skin() for bare Cartesian charts. For consistent charts
    inside figures, override WidgetSkin.chart_skin() and supply that widget skin
    via ChartConfig.get_widget_skin(). Data and geometry are unaffected.

    >>> from unchartable import Skin
    >>> Skin(colors=('#123456',)).colors
    ('#123456',)
    """
    background: str = '#ffffff'
    text: str = '#202638'
    grid: str = '#dfe3ec'
    colors: tuple[str, ...] = ('#4459b8', '#8056ad', '#278478', '#b35345', '#95751e', '#456b86')

    def __post_init__(self):
        import re
        object.__setattr__(self, 'colors', tuple(self.colors))
        if not self.colors or any(not re.fullmatch(r'#[0-9a-fA-F]{6}', c) for c in (self.background, self.text, self.grid, *self.colors)):
            raise ValueError('Skin colors must be six-digit hex colors; provide a nonempty palette')


@dataclass(frozen=True)
class Path:
    """Absolute vector path commands shared by output renderers.

    Parameters and behaviour
    ------------------------
    commands begins with M and contains M/L (2 coordinates), C (6), Q (4),
    and Z (none). Coordinates must be finite. fill/stroke select colours or None;
    width defaults to 1 and must be positive. Invalid commands raise ValueError.
    Use PathView to embed paths in a Figure; Path itself is a scene primitive.

    Examples
    --------
    >>> from unchartable import Path
    >>> Path((('M',0,0),('L',10,10)), stroke='#4459b8').width
    1
    """
    commands: tuple
    fill: str | None = None
    stroke: str | None = None
    width: float = 1

    def __post_init__(self):
        from .chart_model import finite_number
        object.__setattr__(self, 'commands', tuple(tuple(c) for c in self.commands))
        if not self.commands or not self.commands[0] or self.commands[0][0] != 'M':
            raise ValueError('Paths must start with M')
        for command in self.commands:
            if not command or command[0] not in ('M', 'L', 'C', 'Q', 'Z') or len(command)-1 != {'M': 2, 'L': 2, 'C': 6, 'Q': 4, 'Z': 0}[command[0]]:
                raise ValueError('Invalid path command')
            for value in command[1:]:
                finite_number(value)
        finite_number(self.width)
        if self.width <= 0:
            raise ValueError('Path stroke width must be positive')


@dataclass(frozen=True)
class Image:
    """Self-contained PNG bytes; renderers never fetch external image resources."""
    x: float
    y: float
    width: float
    height: float
    data: bytes

    def __post_init__(self):
        from .chart_model import finite_number
        for v in (self.x, self.y, self.width, self.height):
            finite_number(v)
        if self.width <= 0 or self.height <= 0:
            raise ValueError('Image dimensions must be positive')
        if not isinstance(self.data, bytes) or len(self.data) < 24 or self.data[:8] != b'\x89PNG\r\n\x1a\n' or self.data[12:16] != b'IHDR':
            raise ValueError('Image data must be PNG bytes')
