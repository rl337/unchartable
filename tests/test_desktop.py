import unittest
from pyiv import get_injector
from unchartable import Desktop, PlacedWindow, Window, TerminalView, Figure, FigureService, ChartConfig, PillowChartConfig


class DesktopTests(unittest.TestCase):
    def test_windows_compose_on_both_renderers(self):
        desktop = Desktop((PlacedWindow(Window('Console', TerminalView(('ready',))), 20, 40, 300, 180),))
        for config in (ChartConfig, PillowChartConfig):
            service = get_injector(config).inject(FigureService)
            self.assertTrue(service.render(Figure(desktop, 400, 260, padding=0)).data)

    def test_window_bounds_are_explicit(self):
        desktop = Desktop((PlacedWindow(Window('Console', TerminalView(('ready',))), 20, 20, 300, 180),))
        service = get_injector(ChartConfig).inject(FigureService)
        with self.assertRaisesRegex(ValueError, 'menu bar'):
            service.layout(Figure(desktop, 400, 260, padding=0))
