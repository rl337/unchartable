import unittest
from xml.etree import ElementTree as ET
from pyiv import get_injector
from unchartable import ChartConfig, PillowChartConfig, ChartService
from unchartable.text_layout import TextLayout
from unchartable.scene import Scene, Text


class TextLayoutTests(unittest.TestCase):
    def test_shared_metrics_and_layout(self):
        svg = get_injector(ChartConfig).inject(ChartService).renderer
        png = get_injector(PillowChartConfig).inject(ChartService).renderer
        for text in ('AVATAR', 'office ffi', 'Café Ångström', 'e\u0301', '', '   '):
            with self.subTest(text=text):
                self.assertEqual(svg.measure_text(text, 23), png.measure_text(text, 23))
                for family in ('sans-serif', 'monospace'):
                    self.assertEqual(svg.text_layout.shape(text, 23, family), png.text_layout.shape(text, 23, family))

    def test_svg_is_self_contained_paths(self):
        renderer = get_injector(ChartConfig).inject(ChartService).renderer
        scene = Scene(400, 100, (Text(200, 10, 'Café & office', '#000000', 24, 'middle'),))
        root = ET.fromstring(renderer.render(scene).data)
        self.assertFalse(root.findall('.//{*}text'))
        self.assertTrue(root.find('.//{*}path').get('d'))
        self.assertIn('Café & office', ''.join(root.itertext()))

    def test_kerning_and_missing_glyph(self):
        layout = get_injector(ChartConfig).inject(TextLayout)
        self.assertLess(layout.shape('AV', 24).width,
                        layout.shape('A', 24).width + layout.shape('V', 24).width)
        with self.assertRaises(ValueError):
            layout.shape('\U0010ffff', 24)

    def test_independent_rasteriser_without_fonts(self):
        from io import BytesIO
        from PIL import Image
        import resvg_py
        svg = get_injector(ChartConfig).inject(ChartService).renderer
        png = get_injector(PillowChartConfig).inject(ChartService).renderer
        for family in ('sans-serif', 'monospace'):
            for anchor in ('start', 'middle', 'end'):
                with self.subTest(family=family, anchor=anchor):
                    scene = Scene(600, 80, (Text(300, 10, 'AV Café office', '#000000', 24, anchor, family),))
                    left = Image.open(BytesIO(png.render(scene).data)).getchannel('A')
                    right = Image.open(BytesIO(resvg_py.svg_to_bytes(
                        svg_string=svg.render(scene).data.decode(), skip_system_fonts=True))).getchannel('A')
                    a = left.point(lambda v: 255 if v > 127 else 0).getbbox()
                    b = right.point(lambda v: 255 if v > 127 else 0).getbbox()
                    self.assertIsNotNone(a)
                    self.assertIsNotNone(b)
                    self.assertTrue(all(abs(x-y) <= 1 for x, y in zip(a, b)), (a, b))
