import unittest
from pyiv import get_injector
from unchartable import ChartConfig, FigureService, Figure, Row, TextBlock, Button
from unchartable.scene import Group, Text


class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.service = get_injector(ChartConfig).inject(FigureService)

    def test_row_allocates_remaining_pixels(self):
        scene = self.service.layout(Figure(Row((Button('A'), Button('B')), weights=(1,2), gap=10), 400, 100, padding=0))
        children = scene.items[0].children
        self.assertEqual([g.clip[2] for g in children], [130,260])
        self.assertEqual(children[1].x,140)

    def test_wrapping_preserves_words(self):
        text = 'One two three four five six seven eight nine ten'
        scene = self.service.layout(Figure(TextBlock(text), 160, 300, padding=0))
        lines = scene.items[0].children
        self.assertGreater(len(lines),1)
        self.assertEqual(' '.join(n.text for n in lines), text)

    def test_overflow_is_explicit(self):
        for widget in (TextBlock('x'*100), Button('x'*100)):
            with self.subTest(widget=widget), self.assertRaises(ValueError):
                self.service.render(Figure(widget, 100, 100))

    def test_button_state_changes_appearance(self):
        results = [self.service.render(Figure(Button('Run', enabled=v), 200, 100)).data for v in (True, False)]
        self.assertNotEqual(*results)
