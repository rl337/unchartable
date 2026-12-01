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


@dataclass(frozen=True)
class Scene:
    width: int
    height: int
    items: tuple[Rectangle | Polyline | Circle | Text | Group, ...]


@dataclass(frozen=True)
class Skin:
    background: str = '#ffffff'
    text: str = '#202638'
    grid: str = '#dfe3ec'
    colors: tuple[str, ...] = ('#4459b8', '#8056ad', '#278478', '#b35345', '#95751e', '#456b86')

    def __post_init__(self):
        import re
        object.__setattr__(self, 'colors', tuple(self.colors))
        if not self.colors or any(not re.fullmatch(r'#[0-9a-fA-F]{6}', c) for c in (self.background, self.text, self.grid, *self.colors)):
            raise ValueError('Skin colors must be six-digit hex colors; provide a nonempty palette')
