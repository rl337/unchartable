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
        from PIL import Image, ImageDraw
        s = self.options.scale
        image = Image.new('RGBA', (scene.width * s, scene.height * s), (0, 0, 0, 0))
        def paint(image, nodes, ox=0, oy=0):
            from dataclasses import replace
            from PIL import ImageChops
            draw = ImageDraw.Draw(image)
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
                    image.alpha_composite(source, (round(n.x*s), round(n.y*s)))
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
                    canvas = aggdraw.Draw(image)
                    canvas.path(path, aggdraw.Pen(n.stroke, n.width*s) if n.stroke else None, aggdraw.Brush(n.fill) if n.fill else None)
                    canvas.flush()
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
                    run = self.text_layout.shape(n.text, n.size, n.family, self.options.font_path)
                    x = n.x - run.width * {'start': 0, 'middle': .5, 'end': 1}[n.anchor]
                    pen = RasterPen()
                    run.draw(TransformPen(pen, (s, 0, 0, s, 0, 0)), x, n.y)
                    canvas = aggdraw.Draw(image)
                    canvas.path(pen.path, None, aggdraw.Brush(n.fill))
                    canvas.flush()
                else:
                    raise TypeError(f'Unsupported scene primitive: {type(n).__name__}')
        paint(image, scene.items)
        if s > 1:
            image = image.resize((scene.width, scene.height), Image.Resampling.LANCZOS)
        stream = BytesIO()
        image.save(stream, format='PNG')
        return RenderedChart(stream.getvalue(), 'image/png')
