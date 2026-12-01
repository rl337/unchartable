import unittest
from pyiv import get_injector
from unchartable import *
from unchartable.scene import Rectangle,Polyline

class AudioDisplayTests(unittest.TestCase):
    def test_meter_geometry_and_exports(self):
        meter=LevelMeter((-6,-12),('L','R'),peaks=(-3,-6))
        for config in (ChartConfig,PillowChartConfig):
            service=get_injector(config).inject(FigureService)
            scene=service.layout(Figure(meter,400,320,padding=0))
            bars=[n for n in scene.items[0].children if isinstance(n,Rectangle)]
            self.assertGreater(bars[-2].height,0)
            self.assertTrue(service.render(Figure(meter,400,320,padding=0)).data)
    def test_dbfs(self):
        self.assertEqual(dbfs(0),-60)
        self.assertAlmostEqual(dbfs(.5),-6.020599913,places=5)
        with self.assertRaises(ValueError):dbfs(-1)
