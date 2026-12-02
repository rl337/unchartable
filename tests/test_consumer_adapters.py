"""Consumer contracts: real projected inputs and bounded compatibility matrices."""
import copy
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
import xml.etree.ElementTree as ET

from PIL import Image
from pyiv import get_injector
from unchartable import (ChartConfig, PillowChartConfig, SocialsChartService,
                         NeoStudioSceneService, SubmediantDiagramService,
                         socials_chart, socials_skin, submediant_skin, studio_graph)
from unchartable import SocialsPanelService, socials_panels
from unchartable.scene import Group, Text, Circle, Path as VectorPath

FIXTURES = Path(__file__).parent/'fixtures'/'consumers'


def flattened(items):
    for item in items:
        yield item
        if isinstance(item, Group):
            yield from flattened(item.children)


def record(value):
    if isinstance(value, dict):
        return SimpleNamespace(**{key: record(v) for key, v in value.items()})
    if isinstance(value, list):
        return tuple(record(v) for v in value)
    return value


class ConsumerAdaptersTest(unittest.TestCase):
    def test_compact_single_panel_regression(self):
        document = dict(format='studio.panels', version=1, xEdges=[0, 1, 2, 3],
                        x=[.2, 1.3, 2.7], xLabel='Time (seconds)', missingLabel='Gray: missing',
                        panels=[dict(id='p', kind='line', title='Measured signal', unit='V',
                                     yLabel='Voltage', domain=[0, 10],
                                     series=[dict(id='a', label='Signal', values=[2, None, 8])])])
        for config in (ChartConfig, PillowChartConfig):
            service = get_injector(config).inject(SocialsPanelService)
            for settings in ({}, {'title': 'Short'}, {'compact': True}, {'compact': False}):
                with self.subTest(config=config.__name__, settings=settings):
                    scene = service.layout(document, {'skin': 'benthic'} | settings)
                    self.assertGreaterEqual(scene.height-120, 320)
                    items = list(flattened(scene.items))
                    dots = [v for v in items if isinstance(v, Circle)]
                    self.assertEqual(len(dots), 2)  # isolated samples survive the null gap
                    from unchartable.scene import Rectangle, Polyline
                    plot = next(v for v in items if isinstance(v, Rectangle) and v.height == 160)
                    self.assertAlmostEqual((dots[0].x-plot.x)/plot.width, .2/3)
                    self.assertAlmostEqual((dots[1].x-plot.x)/plot.width, 2.7/3)
                    self.assertAlmostEqual((plot.y+plot.height-dots[0].y)/plot.height, .2)
                    self.assertAlmostEqual((plot.y+plot.height-dots[1].y)/plot.height, .8)
                    self.assertFalse(any(isinstance(v, Polyline) and v.width == 3 for v in items))
                    labels = [v.text for v in items if isinstance(v, Text)]
                    self.assertIn('Time (seconds)', labels)
                    self.assert_rendered(service.render(document, {'skin': 'benthic'} | settings),
                                         (scene.width, scene.height))

    def test_panel_coordinates_shares_masks_and_backends(self):
        document = json.loads((FIXTURES/'socials-panels.json').read_text())
        original = copy.deepcopy(document)
        model = socials_panels(document)
        self.assertEqual(model.document['x'], [.2, 1.8, 2.5])
        for config in (ChartConfig, PillowChartConfig):
            service = get_injector(config).inject(SocialsPanelService)
            settings = dict(title='Synthetic audio comparison', skin='benthic', bandPalette='roy-g-biv')
            scene = service.layout(document, settings)
            items = list(flattened(scene.items))
            shares = [r for r in items if getattr(r, 'role', '') == 'panel-share-bin']
            self.assertEqual(len(shares), 4)
            self.assertAlmostEqual(shares[0].height/shares[1].height, 30/70)
            self.assertEqual(len([r for r in items if getattr(r, 'role', '') == 'panel-heatmap-cell']), 4)
            self.assertEqual(len([r for r in items if isinstance(r, Circle)]), 2)
            self.assert_rendered(service.render(document, settings), (scene.width, scene.height))
        self.assertEqual(document, original)
        for change in ('share', 'partial-mask', 'sample', 'scale', 'label'):
            bad = copy.deepcopy(document)
            if change == 'share': bad['panels'][1]['series'][0]['values'][0] = 31
            if change == 'partial-mask': bad['panels'][1]['series'][0]['values'][1] = 0
            if change == 'sample': bad['x'][0] = 1.5
            if change == 'scale': bad['scales'][0]['domain'] = [-5, 10]
            if change == 'label': bad['panels'][2]['rows'][0]['label'] = 'Different'
            with self.subTest(change=change), self.assertRaises(ValueError):
                socials_panels(bad)

    def test_explicit_font_fallback_and_group_alpha(self):
        from unchartable.font_provider import FontProvider
        from unchartable.text_layout import TextLayout
        from unchartable.scene import Scene, Rectangle
        from unchartable.renderers.base import Renderer
        class Fonts(FontProvider):
            def fallback_paths(self, family='sans-serif'):
                return (self.path('sans-serif'),)
        class Config(PillowChartConfig):
            def get_font_provider_class(self): return Fonts
        injector = get_injector(Config)
        text = injector.inject(TextLayout)
        value = 'A‽B'
        run = text.shape(value, 20, 'monospace')
        self.assertAlmostEqual(run.width, sum(text.shape(c, 20, 'sans-serif' if c == '‽' else 'monospace').width for c in value))
        scene = Scene(64, 64, (Group((Rectangle(0, 0, 64, 64, '#ff0000'),), opacity=.5),))
        result = injector.inject(Renderer).render(scene)
        with Image.open(io.BytesIO(result.data)) as image:
            self.assertEqual(image.getpixel((32, 32)), (255, 0, 0, 128))
        svg = get_injector(ChartConfig).inject(Renderer).render(scene)
        self.assertIn(b'opacity="0.5"', svg.data)

    def assert_rendered(self, result, size):
        if result.media_type == 'image/svg+xml':
            root = ET.fromstring(result.data)
            self.assertEqual((int(root.attrib['width']), int(root.attrib['height'])), size)
            self.assertNotIn(b'<text', result.data)
        else:
            with Image.open(io.BytesIO(result.data)) as image:
                image.load()
                self.assertEqual(image.size, size)
                self.assertIsNotNone(image.getbbox())

    def test_socials_modes_skins_and_outputs(self):
        data = {'headers': ['Month', 'A', 'B'], 'rows': [['Jan', '2', '3'], ['Feb', '4', '5']]}
        for config in (ChartConfig, PillowChartConfig):
            service = get_injector(config).inject(SocialsChartService)
            for kind, modes in [('bar', ('grouped', 'stacked', 'share')),
                                ('line', ('line',)), ('area', ('overlay', 'stacked', 'share')),
                                ('pie', ('pie', 'dataset-rings'))]:
                for mode in modes:
                    with self.subTest(backend=config.__name__, kind=kind, mode=mode):
                        settings = dict(type=kind, mode=mode, x='Month', y='A', series=['A', 'B'],
                                        title='Monthly comparison', subtitle='Synthetic measurements',
                                        source='Source: compatibility fixture', skin='dusk', cutout=35)
                        scene = service.layout(data, settings)
                        text = [v.text for v in flattened(scene.items) if isinstance(v, Text)]
                        self.assertIn('Monthly comparison', text)
                        self.assertTrue(any('compatibility' in v for v in text))
                        self.assertEqual(scene.items[0].fill, '#15172e')
                        self.assert_rendered(service.render(data, settings), (1600, 520))
            for name in ('skittles', 'benthic', 'watercolor', 'dusk'):
                palette = socials_skin(name).chart_skin()
                self.assertEqual(len(palette.colors), 6)

    def test_socials_numeric_dates_missing_and_input_immutability(self):
        data = {'headers': ['X', 'Y'], 'rows': [['3', ''], ['1', '2'], ['2', '0']]}
        original = copy.deepcopy(data)
        chart = socials_chart(data, dict(type='line', x='X', series=['Y'], xkind='number'))
        self.assertEqual(chart.x_values, (1., 2., 3.))
        self.assertEqual(chart.series[0].values, (2., 0., None))
        self.assertEqual(data, original)
        dates = {'headers': ['X', 'Y'], 'rows': [['2026-02-01', '2'], ['2026-01-01', '1']]}
        chart = socials_chart(dates, dict(type='line', x='X', series=['Y'], xkind='date'))
        self.assertEqual(chart.x_axis.scale.kind, 'date')
        self.assertLess(chart.x_values[0], chart.x_values[1])
        scatter = socials_chart(data | {'rows': [['1', '2'], ['1', '3']]}, dict(type='scatter', x='X', y='Y'))
        self.assertEqual(scatter.x_values, (1., 1.))

    def test_socials_rejects_semantic_loss(self):
        data = {'headers': ['X', 'Y'], 'rows': [['1', '2'], ['2', '3']]}
        base = dict(type='line', x='X', series=['Y'], xkind='number')
        failures = [dict(family='panels'), dict(type='scatter', mode='density', y='Y'),
                    dict(groupColumn='X'), dict(xkind='category', xlog=True),
                    dict(type='area', mode='overlay', ylog=True), dict(series=['missing']),
                    dict(type='pie', mode='category-rings', y='Y')]
        for change in failures:
            with self.subTest(change=change), self.assertRaises(ValueError):
                socials_chart(data, base | change)
        for value in ('NaN', 'Infinity', '1_000', True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                socials_chart(data | {'rows': [['1', value]]}, base)

    def test_neostudio_actual_linux_nodes_and_state(self):
        document = json.loads((FIXTURES/'neostudio-linux.json').read_text())
        original = copy.deepcopy(document)
        state = {'app.terminal.output': {'text': 'Hello from Unchartable'}}
        for config in (ChartConfig, PillowChartConfig):
            service = get_injector(config).inject(NeoStudioSceneService)
            scene = service.layout(document, state=state)
            texts = [v.text for v in flattened(scene.items) if isinstance(v, Text)]
            self.assertIn('Hello from Unchartable', texts)
            self.assertNotIn('Waiting for the lesson command…', texts)
            self.assertTrue(any(isinstance(v, VectorPath) and v.stroke == '#68717a' for v in flattened(scene.items)))
            self.assert_rendered(service.render(document, state=state), (1280, 720))
        self.assertEqual(document, original)

    def test_neostudio_scroll_clip_and_rejections(self):
        service = get_injector(ChartConfig).inject(NeoStudioSceneService)
        doc = {'canvas': {'width': 640, 'height': 480}, 'nodes': [
            {'id': 'group', 'type': 'group', 'viewport': {'width': 200, 'height': 100, 'content_height': 400,
             'scroll_y': 999, 'scrollbar': {}}, 'children': [{'id': 'text', 'type': 'text', 'text': 'Scroll'}]}]}
        scene = service.layout(doc)
        groups = [g for g in flattened(scene.items) if isinstance(g, Group)]
        self.assertTrue(any(g.y == -300 for g in groups))
        self.assertTrue(any(g.clip == (0, 0, 200, 100) for g in groups))
        for state in ({'unknown': {}}, {'text': {'opacity': 1.5}}, {'text': {'rotation': 30}}):
            with self.subTest(state=state), self.assertRaises(ValueError):
                service.layout(doc, state=state)

    def test_submediant_actual_studio_contract(self):
        studio = record(json.loads((FIXTURES/'submediant-ensemble.json').read_text()))
        graph = studio_graph(studio)
        self.assertEqual(len(graph.nodes), 13)
        self.assertEqual(len(graph.edges), 25)
        self.assertEqual([(e.source, e.source_port, e.target, e.target_port) for e in graph.edges[:23]],
                         [(r.source.device, r.source.port, r.target.device, r.target.port) for r in studio.routing])
        for config in (ChartConfig, PillowChartConfig):
            service = get_injector(config).inject(SubmediantDiagramService)
            self.assert_rendered(service.studio(studio), (1900, 1450))
        palette = SimpleNamespace(background='#111111', ink='#ffffff', edge='#555555', panel='#222222', source_colors=('#123456', '#abcdef'))
        skin = submediant_skin(palette)
        self.assertEqual(skin.schematic_style().connection_palette.cable, '#123456')


if __name__ == '__main__':
    unittest.main()
