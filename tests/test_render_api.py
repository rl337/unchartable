"""The public entry point renders models/components through configured services."""
import unittest
from io import BytesIO
import xml.etree.ElementTree as ET
from PIL import Image
from unchartable import Chart, Series, Figure, PieChart, ChartConfig, PillowChartConfig
from unchartable.scene import Skin


class RenderAPITests(unittest.TestCase):
    def test_models_components_and_figures_in_both_formats(self):
        from unchartable import render
        chart = Chart(('A', 'B'), (Series('Count', (2, 3)),))
        for value, size in ((chart, (960, 540)), (PieChart(('A', 'B'), (2, 3)), (1280, 800)),
                            (Figure(PieChart(('A', 'B'), (2, 3)), 700, 500), (700, 500))):
            with self.subTest(value=type(value).__name__):
                result = render(value)
                svg = ET.fromstring(result.data)
                self.assertEqual((int(svg.attrib['width']), int(svg.attrib['height'])), size)
                self.assertEqual(result.media_type, 'image/svg+xml')
                png = render(value, config=PillowChartConfig)
                self.assertEqual(Image.open(BytesIO(png.data)).size, size)
                self.assertEqual(png.media_type, 'image/png')

    def test_config_customisation_and_invalid_input(self):
        from unchartable import render
        class CustomConfig(ChartConfig):
            def get_skin(self):
                return Skin(background='#123456')
        result = render(Chart(('A',), (Series('Value', (1,)),)), config=CustomConfig)
        self.assertIn(b'#123456', result.data)
        for invalid in (None, 'bar', {'values': [1, 2]}):
            with self.subTest(value=invalid), self.assertRaises(TypeError):
                render(invalid)
