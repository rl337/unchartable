import io
import unittest
import xml.etree.ElementTree as ET

from unchartable import Chart, Series, ChartKind, BarMode, ChartService, ChartConfig, PillowChartConfig
from unchartable.scene import Rectangle, Polyline
from pyiv import get_injector
from PIL import Image


class ChartRenderingTests(unittest.TestCase):
    def service(self, config=ChartConfig):
        return get_injector(config).inject(ChartService)

    def test_all_chart_kinds_both_backends(self):
        for kind in ChartKind:
            for config in (ChartConfig, PillowChartConfig):
                with self.subTest(kind=kind, config=config):
                    chart = Chart(('A', 'B', 'C'), (Series('First', (-2, 0, 4)), Series('Second', (3, 1, 2))), kind=kind, title='Sales & <returns>')
                    result = self.service(config).render(chart)
                    if result.media_type == 'image/svg+xml':
                        root = ET.fromstring(result.data)
                        self.assertEqual(root.attrib['width'], '960')
                        self.assertIn('Sales & <returns>', ''.join(root.itertext()))
                    else:
                        im = Image.open(io.BytesIO(result.data))
                        self.assertEqual(im.size, (960, 540))
                        self.assertGreater(len(im.getcolors(1000000)), 3)

    def test_zero_and_constant_values(self):
        for values in ((0, 0), (3, 3), (-3, -3)):
            with self.subTest(values=values):
                self.service().render(Chart(('A', 'B'), (Series('S', values),)))

    def test_invalid_inputs(self):
        for values in ((float('nan'), 1), (float('inf'), 1), (True, 1), (1,)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                self.service().render(Chart(('A', 'B'), (Series('S', values),)))

    def test_grouped_bars_do_not_overlap(self):
        scene = self.service().layout(Chart(('A',), (Series('One', (2,)), Series('Two', (3,)))))
        bars = [n for n in scene.items if isinstance(n, Rectangle) and n.role == 'bar']
        self.assertEqual(len(bars), 2)
        self.assertLessEqual(bars[0].x + bars[0].width, bars[1].x)

    def test_missing_line_values_break_paths(self):
        chart = Chart(('A', 'B', 'C', 'D', 'E'), (Series('S', (1, 2, None, 3, 4)),), kind=ChartKind.LINE)
        lines = [n for n in self.service().layout(chart).items if isinstance(n, Polyline) and n.role == 'series']
        self.assertEqual([len(n.points) for n in lines], [2, 2])

    def test_share_rejects_undefined_or_negative_rows(self):
        for values in ((0, 1), (-1, 2)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                self.service().render(Chart(('A', 'B'), (Series('S', values),), bar_mode=BarMode.SHARE))

    def test_share_geometry(self):
        chart = Chart(('A',), (Series('One', (1,)), Series('Two', (3,))), bar_mode=BarMode.SHARE)
        bars = [n for n in self.service().layout(chart).items if isinstance(n, Rectangle) and n.role == 'bar']
        self.assertAlmostEqual(bars[1].height / bars[0].height, 3)
        self.assertAlmostEqual(bars[1].y + bars[1].height, bars[0].y)

    def test_invalid_text_fails_before_serialization(self):
        for text in ('bad\x01text', 'two\nlines', '\ud800'):
            with self.subTest(text=repr(text)), self.assertRaises(ValueError):
                self.service().render(Chart(('A',), (Series('S', (1,)),), title=text))

    def test_numeric_scatter_positions(self):
        from unchartable.scene import Circle
        chart = Chart(('A', 'B', 'C'), (Series('S', (1, 2, 3)),), kind=ChartKind.SCATTER, x_values=(0, 1, 10))
        dots = [n for n in self.service().layout(chart).items if isinstance(n, Circle)]
        self.assertAlmostEqual((dots[2].x-dots[0].x)/(dots[1].x-dots[0].x), 10)

    def test_signed_stack_separates_positive_and_negative(self):
        chart = Chart(('A',), (Series('One', (2,)), Series('Two', (-3,)), Series('Three', (4,))), bar_mode=BarMode.STACKED)
        bars = [n for n in self.service().layout(chart).items if isinstance(n, Rectangle) and n.role == 'bar']
        self.assertAlmostEqual(bars[0].y+bars[0].height, bars[1].y)
        self.assertAlmostEqual(bars[2].y+bars[2].height, bars[0].y)
        self.assertAlmostEqual(bars[2].height/bars[0].height, 2)

    def test_both_renderers_accept_identical_scene(self):
        scene = self.service().layout(Chart(('A', 'B'), (Series('S', (1, 3)),)))
        for config in (ChartConfig, PillowChartConfig):
            self.assertTrue(self.service(config).renderer.render(scene).data)

    def test_svg_does_not_import_pillow(self):
        import subprocess
        import sys
        code = "import sys; from unchartable import *; create_chart_service().render(Chart(('A',), (Series('S', (1,)),))); assert not any(k == 'PIL' or k.startswith('PIL.') for k in sys.modules)"
        subprocess.run([sys.executable, '-c', code], check=True)

    def test_large_finite_ranges_render_in_both_backends(self):
        for config in (ChartConfig, PillowChartConfig):
            with self.subTest(config=config):
                chart = Chart(('A', 'B'), (Series('S', (0., 1e308)),), kind=ChartKind.LINE, x_values=(0., 1e308))
                result = self.service(config).render(chart)
                if result.media_type == 'image/svg+xml':
                    self.assertNotIn(b'inf', result.data)
                else:
                    Image.open(io.BytesIO(result.data)).load()

    def test_close_tick_labels_remain_distinct(self):
        from unchartable.scene import Text
        chart = Chart(('A', 'B'), (Series('S', (1000., 1001.)),), kind=ChartKind.LINE)
        labels = [n.text for n in self.service().layout(chart).items if isinstance(n, Text) and n.anchor == 'end']
        self.assertEqual(len(set(labels)), 6)

    def test_renderer_override_uses_pyiv_hook(self):
        from unchartable.renderers.svg_renderer import SVGRenderer
        class CustomRenderer(SVGRenderer):
            pass
        class CustomConfig(ChartConfig):
            def get_renderer_class(self):
                return CustomRenderer
        self.assertIsInstance(self.service(CustomConfig).renderer, CustomRenderer)


if __name__ == '__main__':
    unittest.main()
