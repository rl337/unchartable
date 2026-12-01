"""Renderer contract, including text measurement for layout."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from unchartable.scene import Scene


@dataclass(frozen=True)
class RenderedChart:
    data: bytes
    media_type: str


class Renderer(ABC):
    @abstractmethod
    def measure_text(self, text: str, size: int, family: str = 'sans-serif') -> float:
        """Return text width in scene units."""

    @abstractmethod
    def render(self, scene: Scene) -> RenderedChart:
        """Serialize a fully laid-out scene without changing chart semantics."""
