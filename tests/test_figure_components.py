import io
import unittest
import xml.etree.ElementTree as ET
from PIL import Image
from unchartable import Chart, Series, ChartConfig, PillowChartConfig
from unchartable.components import Figure, Window, ChartView, TerminalView, Column
from unchartable.figure_service import FigureService
from unchartable.widget_skin import AquaSkin, WidgetSkin
from unchartable.scene import Scene, Group, Rectangle
from pyiv import get_injector


class FigureTests(unittest.TestCase):
    def test_window_chart_and_terminal_both_backends(self):
        chart = Chart(('A', 'B'), (Series('Sample', (2, 5)),), title='Measured & compared')
        figure = Figure(Window('Analysis', Column((ChartView(chart), TerminalView(('> render', 'done'))), weights=(3, 1))), 960, 740)
        for base in (ChartConfig, PillowChartConfig):
            for skin_type in (WidgetSkin, AquaSkin):
                class Config(base):
                    def get_widget_skin(self):
                        return skin_type()
                with self.subTest(base=base, skin=skin_type):
                    result = get_injector(Config).inject(FigureService).render(figure)
                    if result.media_type == 'image/svg+xml':
                        root = ET.fromstring(result.data)
                        self.assertIn('Measured & compared', ''.join(root.itertext()))
                        self.assertTrue(root.findall('.//{*}clipPath'))
                    else:
                        im = Image.open(io.BytesIO(result.data))
                        self.assertEqual(im.mode, 'RGBA')
                        self.assertEqual(im.size, (960, 740))

    def test_translated_nested_clipping(self):
        renderer = get_injector(PillowChartConfig).inject(FigureService).renderer
        scene = Scene(80, 80, (Group((Group((Rectangle(-10, -10, 60, 60, '#ff0000'),), 5, 5, (0, 0, 10, 10)),), 20, 20, (0, 0, 40, 40)),))
        im = Image.open(io.BytesIO(renderer.render(scene).data))
        self.assertEqual(im.getpixel((30, 30)), (255, 0, 0, 255))
        self.assertEqual(im.getpixel((15, 15))[3], 0)
        self.assertEqual(im.getpixel((40, 40))[3], 0)

    def test_small_window_fails(self):
        service = get_injector(ChartConfig).inject(FigureService)
        with self.assertRaises(ValueError):
            service.render(Figure(Window('Small', ChartView(Chart(('A',), (Series('S', (1,)),)))), 200, 150))
