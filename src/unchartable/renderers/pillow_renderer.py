"""Optional Pillow raster backend with supersampling."""
from io import BytesIO
from dataclasses import dataclass
from unchartable.scene import Rectangle, Polyline, Circle, Text, Scene, Group, Path, Image as SceneImage
from .base import Renderer, RenderedChart
from unchartable.font_provider import FontProvider
from unchartable.text_layout import TextLayout


@dataclass(frozen=True)
class PillowOptions:
    scale: int = 2
    font_path: str | None = None

    def __post_init__(self):
        if type(self.scale) is not int or not 1 <= self.scale <= 4:
            raise ValueError('Supersampling scale must be 1–4')


class PillowRenderer(Renderer):
    def __init__(self, options: PillowOptions, fonts: FontProvider, text_layout: TextLayout):
        self.options = options
        self.fonts = fonts
        self.text_layout = text_layout

    def font(self, size, family="sans-serif"):
        from PIL import ImageFont
        if self.options.font_path:
            return ImageFont.truetype(self.options.font_path, size)
        return ImageFont.truetype(str(self.fonts.path(family)), size)

    def measure_text(self, text: str, size: int, family: str = 'sans-serif') -> float:
        return self.text_layout.shape(text, size, family, font_path=self.options.font_path).width

    def render(self, scene: Scene) -> RenderedChart:
        image = self.render_rgba(scene)
        stream = BytesIO()
        image.save(stream, format='PNG')
        return RenderedChart(stream.getvalue(), 'image/png')

    def render_rgba(self, scene: Scene):
        """Return a new caller-owned Pillow RGBA image, without PNG encoding.

        Channels are 8-bit straight (unassociated) RGBA in sRGB colour space.
        Coverage lives in alpha; zero-alpha RGB is unspecified. Image.size is
        (scene.width, scene.height). tobytes() gives packed row-major RGBA bytes,
        four bytes per pixel and width*4 bytes per row. Mutating the returned
        image never changes a later render. No image or scene pixels are cached.
        PNG encoding uses this exact drawing path, so decoded pixels agree.
        Reuse the renderer through a PillowChartConfig injector to reuse fonts.
        """
        from PIL import Image, ImageDraw
        s = self.options.scale
        image = Image.new('RGBA', (scene.width * s, scene.height * s), (0, 0, 0, 0))
        def composite_path(target, path, fill=None, stroke=None, width=1):
            # Rasterise coverage independently of colour. aggdraw's RGBA edge
            # blending is not straight-alpha source-over on transparent pixels.
            import aggdraw
            from PIL import ImageColor
            for colour, is_stroke in ((fill, False), (stroke, True)):
                if colour is None:
                    continue
                rgba = ImageColor.getcolor(colour, 'RGBA')
                mask = Image.new('L', target.size, 0)
                canvas = aggdraw.Draw(mask)
                canvas.path(path, aggdraw.Pen(255, width) if is_stroke else None,
                            None if is_stroke else aggdraw.Brush(255))
                canvas.flush()
                if rgba[3] != 255:
                    mask = mask.point(lambda coverage: round(coverage*rgba[3]/255))
                layer = Image.new('RGBA', target.size, rgba[:3]+(0,))
                layer.putalpha(mask)
                target.alpha_composite(layer)

        def paint(image, nodes, ox=0, oy=0):
            from dataclasses import replace
            from PIL import ImageChops
            for original in nodes:
                n = original
                if isinstance(n, Group):
                    layer = Image.new('RGBA', image.size)
                    gx, gy = ox+n.x, oy+n.y
                    paint(layer, n.children, gx, gy)
                    if n.opacity != 1:
                        layer.putalpha(layer.getchannel('A').point(lambda value: round(value*n.opacity)))
                    if n.clip is not None:
                        x, y, w, h = n.clip
                        mask = Image.new('L', image.size)
                        bounds = (round((gx+x)*s), round((gy+y)*s), round((gx+x+w)*s), round((gy+y+h)*s))
                        mask.paste(255, bounds)
                        layer.putalpha(ImageChops.multiply(layer.getchannel('A'), mask))
                    image.alpha_composite(layer)
                    continue
                from PIL import ImageColor
                colours = ((n.fill,) if isinstance(n, (Rectangle, Circle)) else
                           (n.stroke, n.fill) if isinstance(n, Polyline) else ())
                opaque_flat = bool(colours) and all(
                    c is None or ImageColor.getcolor(c, 'RGBA')[3] == 255 for c in colours)
                layer = image if opaque_flat else Image.new('RGBA', image.size)
                draw = ImageDraw.Draw(layer)
                if isinstance(n, (Rectangle, Circle, Text, SceneImage)):
                    n = replace(n, x=n.x+ox, y=n.y+oy)
                elif isinstance(n, Polyline):
                    n = replace(n, points=tuple((x+ox, y+oy) for x,y in n.points))
                if isinstance(n, Rectangle):
                    if n.width > 0 and n.height > 0:
                        draw.rounded_rectangle((n.x*s, n.y*s, (n.x+n.width)*s, (n.y+n.height)*s), radius=n.radius*s, fill=n.fill)
                elif isinstance(n, Circle):
                    draw.ellipse(((n.x-n.radius)*s, (n.y-n.radius)*s, (n.x+n.radius)*s, (n.y+n.radius)*s), fill=n.fill)
                elif isinstance(n, Polyline):
                    points = [(x*s, y*s) for x, y in n.points]
                    if n.closed and n.fill:
                        draw.polygon(points, fill=n.fill)
                    if len(points) > 1:
                        draw.line(points + points[:1] if n.closed else points, fill=n.stroke, width=max(1, round(n.width*s)), joint='curve')
                elif isinstance(n, SceneImage):
                    source = Image.open(BytesIO(n.data)).convert('RGBA')
                    source = source.resize((max(1, round(n.width*s)), max(1, round(n.height*s))), Image.Resampling.LANCZOS)
                    layer.alpha_composite(source, (round(n.x*s), round(n.y*s)))
                elif isinstance(n, Path):
                    import aggdraw
                    path = aggdraw.Path()
                    current = start = (0, 0)
                    for command in n.commands:
                        op, *values = command
                        points = [(values[i]*s+ox*s, values[i+1]*s+oy*s) for i in range(0, len(values), 2)]
                        if op == 'M':
                            path.moveto(*points[0]); start = points[0]
                        elif op == 'L': path.lineto(*points[0])
                        elif op == 'C': path.curveto(*points[0], *points[1], *points[2])
                        elif op == 'Q':
                            control, end = points
                            a = tuple(current[i]+2/3*(control[i]-current[i]) for i in (0, 1))
                            b = tuple(end[i]+2/3*(control[i]-end[i]) for i in (0, 1))
                            path.curveto(*a, *b, *end)
                        elif op == 'Z':
                            path.close(); current = start
                        if points: current = points[-1]
                    composite_path(layer, path, n.fill, n.stroke, n.width*s)
                elif isinstance(n, Text):
                    import aggdraw
                    from fontTools.pens.basePen import BasePen
                    from fontTools.pens.transformPen import TransformPen
                    class RasterPen(BasePen):
                        def __init__(self):
                            super().__init__(None)
                            self.path = aggdraw.Path()
                        def _moveTo(self, p): self.path.moveto(*p)
                        def _lineTo(self, p): self.path.lineto(*p)
                        def _curveToOne(self, a, b, c): self.path.curveto(*a, *b, *c)
                        def _closePath(self): self.path.close()
                    run = self.text_layout.shape(n.text, n.size, n.family, self.options.font_path, weight=n.weight, style=n.style)
                    from unchartable.text_geometry import draw_text
                    pen = RasterPen()
                    draw_text(run,n,TransformPen(pen,(s,0,0,s,0,0)))
                    composite_path(layer, pen.path, n.fill)
                else:
                    raise TypeError(f'Unsupported scene primitive: {type(n).__name__}')
                if layer is not image:
                    image.alpha_composite(layer)
        paint(image, scene.items)
        if s > 1:
            # Area reconstruction has nonnegative weights: uniform opacity cannot
            # overshoot, while composited overlaps retain their legitimate alpha.
            image = image.resize((scene.width, scene.height), Image.Resampling.BOX)
        return image
