"""Straight-alpha regression coverage for issue #3, independent of production media."""
import io
import unittest
from PIL import Image
from pyiv import get_injector
from unchartable import PillowChartConfig
from unchartable.renderers.base import Renderer
from unchartable.renderers.pillow_renderer import PillowOptions
from unchartable.scene import Scene, Text, Path, Rectangle, Group, Image as SceneImage


def renderer(scale):
    class Config(PillowChartConfig):
        def get_pillow_options(self):
            return PillowOptions(scale=scale)
    return get_injector(Config).inject(Renderer)


def pixels(renderer, items, size=(300, 100)):
    return Image.open(io.BytesIO(renderer.render(Scene(*size, tuple(items))).data)).convert('RGBA')


class RasterAlphaTest(unittest.TestCase):
    def test_coloured_ink_edges_keep_colour_at_every_scale(self):
        for scale in range(1, 5):
            for colour, channel in (('#ff0000', 0), ('#00ff00', 1), ('#0000ff', 2)):
                for primitive in (Text(20, 20, 'Hello gyp', colour, 40),
                                  Path((('M', 20.3, 20.7), ('L', 100.6, 65.2), ('L', 20.3, 70.4), ('Z',)), fill=colour),
                                  Path((('M', 20.3, 20.7), ('L', 100.6, 65.2)), stroke=colour, width=3)):
                    with self.subTest(scale=scale, colour=colour, primitive=type(primitive).__name__):
                        image = pixels(renderer(scale), [primitive])
                        edges = [p for p in image.getdata() if 32 < p[3] < 224]
                        self.assertTrue(edges)
                        # Resampling/8-bit rounding may lose a few colour levels.
                        self.assertGreaterEqual(min(p[channel] for p in edges), 250)
                        for background in ((0, 0, 0, 255), (255, 255, 255, 255), (255, 0, 255, 255)):
                            composed = Image.alpha_composite(Image.new('RGBA', image.size, background), image)
                            for xy in ((x, y) for y in range(image.height) for x in range(image.width)):
                                p = image.getpixel(xy)
                                if 32 < p[3] < 224:
                                    expected = round(255*p[3]/255 + background[channel]*(1-p[3]/255))
                                    self.assertLessEqual(abs(composed.getpixel(xy)[channel]-expected), 5)
                                    break

    def test_overlap_opacity_clip_and_embedded_image(self):
        source = Image.new('RGBA', (8, 8), (0, 255, 0, 128))
        stream = io.BytesIO(); source.save(stream, format='PNG')
        for scale in range(1, 5):
            with self.subTest(scale=scale):
                image = pixels(renderer(scale), [
                    Rectangle(0, 0, 80, 80, '#ff0000'),
                    Group((Group((Path((('M', 0, 0), ('L', 80, 0), ('L', 80, 80), ('L', 0, 80), ('Z',)), fill='#0000ff'),), opacity=.5),), clip=(0, 0, 40, 80)),
                    SceneImage(50, 10, 20, 20, stream.getvalue()),
                ], (80, 80))
                for xy, expected in (((20, 40), (127, 0, 128, 255)),
                                     ((60, 50), (255, 0, 0, 255)),
                                     ((60, 20), (127, 128, 0, 255))):
                    self.assertTrue(all(abs(a-b) <= 1 for a,b in zip(image.getpixel(xy), expected)), image.getpixel(xy))

    def test_translucent_path_preserves_alpha_and_source_over(self):
        for scale in range(1, 5):
            image = pixels(renderer(scale), [
                Rectangle(0, 0, 80, 80, '#ff000080'),
                Path((('M', 10, 10), ('L', 70, 10), ('L', 70, 70), ('L', 10, 70), ('Z',)), fill='#0000ff80')
            ], (80, 80))
            self.assertTrue(all(abs(a-b) <= 1 for a,b in zip(image.getpixel((40, 40)), (85, 0, 170, 192))))


class RasterOwnershipTest(unittest.TestCase):
    def test_raw_pixels_match_png_and_are_owned_by_caller(self):
        r = renderer(2)
        scene = Scene(100, 60, (Text(5, 5, 'gyp', '#ff0000', 24),))
        raw = r.render_rgba(scene)
        decoded = Image.open(io.BytesIO(r.render(scene).data)).convert('RGBA')
        self.assertEqual(raw.mode, 'RGBA')
        self.assertEqual(raw.size, (100, 60))
        self.assertEqual(len(raw.tobytes()), 100*60*4)
        self.assertEqual(raw.tobytes(), decoded.tobytes())
        raw.paste((0, 255, 0, 255), (0, 0, 100, 60))
        self.assertEqual(r.render_rgba(scene).tobytes(), decoded.tobytes())
