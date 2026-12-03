"""Native regressions retained from consumer integration bug reports."""
import copy
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
import xml.etree.ElementTree as ET

from PIL import Image
from pyiv import get_injector
from unchartable import (ChartConfig, PillowChartConfig, ResolvedSceneService,
    create_figure_composer, create_figure_service, Figure, CompositionOptions,
    ScientificPanels, ScientificPanel, PanelSeries, palette_skin)
from native_regression_models import PANELS, ENSEMBLE
from dataclasses import replace
from unchartable.scene import Group, Text, Circle, Path as VectorPath

FIXTURES = Path(__file__).parent/'fixtures'/'consumers'


def flattened(items):
    for item in items:
        yield item
        if isinstance(item, Group):
            yield from flattened(item.children)




class NativeConsumerRegressionTest(unittest.TestCase):
    def test_compact_single_panel_regression(self):
        model=ScientificPanels((0,1,2,3),(.2,1.3,2.7),
            (ScientificPanel('p','Measured signal','V','Voltage',
                (PanelSeries('a','Signal',(2,None,8)),),domain=(0,10)),),
            'Time (seconds)','Gray: missing')
        for config in (ChartConfig, PillowChartConfig):
            service = create_figure_composer(config)
            for settings in ({}, {'title': 'Short'}, {'compact': True}, {'compact': False}):
                with self.subTest(config=config.__name__, settings=settings):
                    scene = service.layout(model, CompositionOptions(side='left', **settings))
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
                    self.assert_rendered(service.render(model, CompositionOptions(side='left', **settings)),
                                         (scene.width, scene.height))

    def test_panel_coordinates_shares_masks_and_backends(self):
        document = json.loads((FIXTURES/'socials-panels.json').read_text())
        original = copy.deepcopy(document)
        model = PANELS
        self.assertEqual(model.document['x'], [.2, 1.8, 2.5])
        for config in (ChartConfig, PillowChartConfig):
            service = create_figure_composer(config)
            settings = CompositionOptions(title='Synthetic audio comparison',side='left')
            model=replace(model,band_palette='roy-g-biv')
            scene = service.layout(model, settings)
            items = list(flattened(scene.items))
            shares = [r for r in items if getattr(r, 'role', '') == 'panel-share-bin']
            self.assertEqual(len(shares), 4)
            self.assertAlmostEqual(shares[0].height/shares[1].height, 30/70)
            self.assertEqual(len([r for r in items if getattr(r, 'role', '') == 'panel-heatmap-cell']), 4)
            self.assertEqual(len([r for r in items if isinstance(r, Circle)]), 2)
            self.assert_rendered(service.render(model, settings), (scene.width, scene.height))
        self.assertEqual(document, original)
        # Preserve invalid share, sample, scale and shared-label validation natively.
        for change in ('share', 'partial-mask', 'sample', 'scale', 'label'):
            with self.subTest(change=change), self.assertRaises(ValueError):
                if change in ('share','partial-mask'):
                    share=model.panels[1]
                    values=(31,None,40) if change=='share' else (30,0,40)
                    replace(model,panels=(replace(share,series=(replace(share.series[0],values=values),share.series[1])),))
                elif change=='sample':replace(model,x=(1.5,1.8,2.5))
                elif change=='scale':replace(model,scales=(replace(model.scales[0],domain=(-5,10)),))
                else:
                    heat=model.panels[2]
                    replace(model,panels=(*model.panels[:2],replace(heat,series=(replace(heat.series[0],label='Different'),heat.series[1]))))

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




    def test_neostudio_actual_linux_nodes_and_state(self):
        document = json.loads((FIXTURES/'neostudio-linux.json').read_text())
        original = copy.deepcopy(document)
        state = {'app.terminal.output': {'text': 'Hello from Unchartable'}}
        for config in (ChartConfig, PillowChartConfig):
            service = get_injector(config).inject(ResolvedSceneService)
            scene = service.layout(document, state=state)
            texts = [v.text for v in flattened(scene.items) if isinstance(v, Text)]
            self.assertIn('Hello from Unchartable', texts)
            self.assertNotIn('Waiting for the lesson command…', texts)
            self.assertTrue(any(isinstance(v, VectorPath) and v.stroke == '#68717a' for v in flattened(scene.items)))
            self.assert_rendered(service.render(document, state=state), (1280, 720))
        self.assertEqual(document, original)

    def test_neostudio_scroll_clip_and_rejections(self):
        service = get_injector(ChartConfig).inject(ResolvedSceneService)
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

    def test_retained_ensemble_graph(self):
        graph=ENSEMBLE
        self.assertEqual(len(graph.nodes),13)
        self.assertEqual(len(graph.edges),25)
        original=json.loads((FIXTURES/'submediant-ensemble.json').read_text())
        self.assertEqual([(e.source,e.source_port,e.target,e.target_port) for e in graph.edges[:23]],
            [(r['source']['device'],r['source']['port'],r['target']['device'],r['target']['port']) for r in original['routing']])
        for config in (ChartConfig,PillowChartConfig):
            self.assert_rendered(create_figure_service(config).render(Figure(graph,1900,1450)),(1900,1450))


if __name__ == '__main__':
    unittest.main()
