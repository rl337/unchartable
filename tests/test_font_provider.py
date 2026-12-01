import unittest
from PIL import ImageFont
from pyiv import get_injector
from unchartable import PillowChartConfig, ChartService
from unchartable.font_provider import FontProvider


class FontTests(unittest.TestCase):
    def test_packaged_faces(self):
        renderer = get_injector(PillowChartConfig).inject(ChartService).renderer
        for role, name in (('sans-serif','Inter'),('monospace','Roboto Mono')):
            with self.subTest(role=role):
                path = FontProvider().path(role)
                self.assertTrue(path.is_file())
                self.assertEqual(renderer.font(16, role).getname()[0], name)
        mono = renderer.font(16, 'monospace')
        self.assertAlmostEqual(mono.getlength('iiii'), mono.getlength('WWWW'))

    def test_provider_hook(self):
        class CustomFonts(FontProvider):
            def path(self, family='sans-serif'):
                return super().path('monospace')
        class Config(PillowChartConfig):
            def get_font_provider_class(self):
                return CustomFonts
        renderer = get_injector(Config).inject(ChartService).renderer
        self.assertEqual(renderer.font(16).getname()[0], 'Roboto Mono')
