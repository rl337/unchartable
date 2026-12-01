"""Skin-owned schematic paint tokens in logical scene pixels."""
from dataclasses import dataclass
import math
from .scene import Skin


@dataclass(frozen=True)
class SchematicStyle:
    foreground: str = '#253048'
    background: str = '#ffffff'
    border: str = '#dfe3ec'
    stroke_width: float = 1.8
    border_width: float = 1

    def __post_init__(self):
        Skin(background=self.background, text=self.foreground, grid=self.border)
        for name, upper in (('stroke_width', 3.5), ('border_width', 4)):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not .5 <= value <= upper:
                raise ValueError(f'{name} must be between 0.5 and {upper} scene pixels')

    @property
    def line_scale(self):
        return self.stroke_width / 1.8
