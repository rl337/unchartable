"""Renderer contract, including text measurement for layout."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from unchartable.scene import Scene


@dataclass(frozen=True)
class RenderedChart:
    """Encoded result of rendering; no file is written automatically.

    Attributes
    ----------
    data : bytes
        Complete encoded image. Use Path(path).write_bytes(result.data).
    media_type : str
        'image/svg+xml' for SVG or 'image/png' for the bundled Pillow renderer.
        The caller's filename does not change the selected encoding.

    >>> from unchartable import Chart, Series, render
    >>> result = render(Chart(('A',), (Series('Value', (1,)),)))
    >>> isinstance(result.data, bytes), result.media_type
    (True, 'image/svg+xml')
    """
    data: bytes
    media_type: str


class Renderer(ABC):
    @abstractmethod
    def measure_text(self, text: str, size: int, family: str = 'sans-serif') -> float:
        """Return text width in scene units."""

    @abstractmethod
    def render(self, scene: Scene) -> RenderedChart:
        """Serialize a fully laid-out scene without changing chart semantics."""
