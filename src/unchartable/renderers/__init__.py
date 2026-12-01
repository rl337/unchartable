"""Output adapters; importing this package does not import Pillow."""
from .base import Renderer, RenderedChart
from .svg_renderer import SVGRenderer

__all__ = ['Renderer', 'RenderedChart', 'SVGRenderer']
