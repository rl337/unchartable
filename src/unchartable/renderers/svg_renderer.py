"""Standard-library SVG output; no raster dependency."""
import unicodedata
from xml.etree.ElementTree import Element, SubElement, tostring
from unchartable.scene import Rectangle, Polyline, Circle, Text, Scene
from .base import Renderer, RenderedChart


class SVGRenderer(Renderer):
    def measure_text(self, text: str, size: int) -> float:
        # Conservative fallback metrics: exact font metrics require a font provider.
        return sum(1.1 if unicodedata.east_asian_width(c) in ('W', 'F') else .8 for c in text) * size

    def render(self, scene: Scene) -> RenderedChart:
        root = Element('svg', xmlns='http://www.w3.org/2000/svg', width=str(scene.width), height=str(scene.height), viewBox=f'0 0 {scene.width} {scene.height}')
        for n in scene.items:
            if isinstance(n, Rectangle):
                SubElement(root, 'rect', x=str(n.x), y=str(n.y), width=str(n.width), height=str(n.height), fill=n.fill)
            elif isinstance(n, Polyline):
                SubElement(root, 'polygon' if n.closed else 'polyline', points=' '.join(f'{x},{y}' for x, y in n.points), stroke=n.stroke, **{'stroke-width': str(n.width), 'fill': n.fill or 'none', 'stroke-linejoin': 'round'})
            elif isinstance(n, Circle):
                SubElement(root, 'circle', cx=str(n.x), cy=str(n.y), r=str(n.radius), fill=n.fill)
            elif isinstance(n, Text):
                element = SubElement(root, 'text', x=str(n.x), y=str(n.y), fill=n.fill, **{'font-family': 'sans-serif', 'font-size': str(n.size), 'text-anchor': n.anchor, 'dominant-baseline': 'hanging'})
                element.text = n.text
            else:
                raise TypeError(f'Unsupported scene primitive: {type(n).__name__}')
        return RenderedChart(tostring(root, encoding='utf-8', xml_declaration=True), 'image/svg+xml')
