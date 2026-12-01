"""Optional Pillow raster backend with supersampling."""
from io import BytesIO
from dataclasses import dataclass
from unchartable.scene import Rectangle, Polyline, Circle, Text, Scene
from .base import Renderer, RenderedChart


@dataclass(frozen=True)
class PillowOptions:
    scale: int = 2
    font_path: str | None = None

    def __post_init__(self):
        if type(self.scale) is not int or not 1 <= self.scale <= 4:
            raise ValueError('Supersampling scale must be 1–4')


class PillowRenderer(Renderer):
    def __init__(self, options: PillowOptions):
        self.options = options

    def font(self, size):
        from PIL import ImageFont
        if self.options.font_path:
            return ImageFont.truetype(self.options.font_path, size)
        return ImageFont.load_default(size=size)

    def measure_text(self, text: str, size: int) -> float:
        return self.font(size).getlength(text)

    def render(self, scene: Scene) -> RenderedChart:
        from PIL import Image, ImageDraw
        s = self.options.scale
        image = Image.new('RGB', (scene.width * s, scene.height * s), 'white')
        draw = ImageDraw.Draw(image)
        for n in scene.items:
            if isinstance(n, Rectangle):
                if n.width > 0 and n.height > 0:
                    draw.rectangle((n.x*s, n.y*s, (n.x+n.width)*s, (n.y+n.height)*s), fill=n.fill)
            elif isinstance(n, Circle):
                draw.ellipse(((n.x-n.radius)*s, (n.y-n.radius)*s, (n.x+n.radius)*s, (n.y+n.radius)*s), fill=n.fill)
            elif isinstance(n, Polyline):
                points = [(x*s, y*s) for x, y in n.points]
                if n.closed and n.fill:
                    draw.polygon(points, fill=n.fill)
                if len(points) > 1:
                    draw.line(points + points[:1] if n.closed else points, fill=n.stroke, width=max(1, round(n.width*s)), joint='curve')
            elif isinstance(n, Text):
                draw.text((n.x*s, n.y*s), n.text, fill=n.fill, font=self.font(n.size*s), anchor={'start': 'lt', 'middle': 'mt', 'end': 'rt'}[n.anchor])
            else:
                raise TypeError(f'Unsupported scene primitive: {type(n).__name__}')
        if s > 1:
            image = image.resize((scene.width, scene.height), Image.Resampling.LANCZOS)
        stream = BytesIO()
        image.save(stream, format='PNG')
        return RenderedChart(stream.getvalue(), 'image/png')
