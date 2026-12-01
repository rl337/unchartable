"""Portable SVG output with shaped text outlines; no raster dependency."""
from fontTools.pens.svgPathPen import SVGPathPen
from unchartable.text_layout import TextLayout
from xml.etree.ElementTree import Element, SubElement, tostring
from unchartable.scene import Rectangle, Polyline, Circle, Text, Scene, Group
from .base import Renderer, RenderedChart


class SVGRenderer(Renderer):
    def __init__(self, text_layout: TextLayout):
        self.text_layout = text_layout

    def measure_text(self, text: str, size: int) -> float:
        return self.text_layout.shape(text, size).width

    def render(self, scene: Scene) -> RenderedChart:
        root = Element('svg', xmlns='http://www.w3.org/2000/svg', width=str(scene.width), height=str(scene.height), viewBox=f'0 0 {scene.width} {scene.height}')
        def emit(parent, nodes):
            for n in nodes:
                if isinstance(n, Group):
                    group = SubElement(parent, 'g', transform=f'translate({n.x} {n.y})')
                    if n.clip is not None:
                        clip_id = f'clip-{len(list(root.iter()))}'
                        definition = SubElement(root, 'defs')
                        clip = SubElement(definition, 'clipPath', id=clip_id, clipPathUnits='userSpaceOnUse')
                        x, y, w, h = n.clip
                        SubElement(clip, 'rect', x=str(x), y=str(y), width=str(w), height=str(h))
                        group.set('clip-path', f'url(#{clip_id})')
                    emit(group, n.children)
                elif isinstance(n, Rectangle):
                    SubElement(parent, 'rect', x=str(n.x), y=str(n.y), width=str(n.width), height=str(n.height), fill=n.fill, rx=str(n.radius))
                elif isinstance(n, Polyline):
                    SubElement(parent, 'polygon' if n.closed else 'polyline', points=' '.join(f'{x},{y}' for x, y in n.points), stroke=n.stroke, **{'stroke-width': str(n.width), 'fill': n.fill or 'none', 'stroke-linejoin': 'round'})
                elif isinstance(n, Circle):
                    SubElement(parent, 'circle', cx=str(n.x), cy=str(n.y), r=str(n.radius), fill=n.fill)
                elif isinstance(n, Text):
                    run = self.text_layout.shape(n.text, n.size, n.family)
                    x = n.x - run.width * {'start': 0, 'middle': .5, 'end': 1}[n.anchor]
                    pen = SVGPathPen(None)
                    run.draw(pen, x, n.y)
                    group = SubElement(parent, 'g', **{'aria-label': n.text, 'role': 'img'})
                    SubElement(group, 'title').text = n.text
                    SubElement(group, 'path', d=pen.getCommands(), fill=n.fill)
                else:
                    raise TypeError(f'Unsupported scene primitive: {type(n).__name__}')
        emit(root, scene.items)
        return RenderedChart(tostring(root, encoding='utf-8', xml_declaration=True), 'image/svg+xml')
