"""Acceptance fixtures for the first four shared-rendering implementation chunks."""
from dataclasses import replace
from io import BytesIO
import math
import struct
import unittest
from PIL import Image as PILImage
from fontTools.pens.boundsPen import BoundsPen
from pyiv import get_injector
from unchartable import (ChartConfig, PillowChartConfig, TextLayout, Scene, Text,
    Rectangle, Group, SceneImage as Image, SceneLimits, create_scene_service, render, Chart, Series,
    CategoryShareRings, GaussianScatter, gaussian_grid, Scale, FigureAnnotation,
    AnnotatedFigure, Figure, SocialsChartService, socials_chart, NeoStudioSceneService)


class SceneAcceptance(unittest.TestCase):
    def test_validation_without_encoding_and_owned_pixels(self):
        service=create_scene_service(PillowChartConfig)
        scene=Scene(100,60,(Text(2,2,'Hello','#ff0000'),))
        self.assertIs(service.layout(scene),scene)
        raw=service.render_rgba(scene)
        self.assertEqual(raw.tobytes(),PILImage.open(BytesIO(service.render(scene).data)).tobytes())
        raw.paste('blue',(0,0,100,60))
        self.assertNotEqual(raw.tobytes(),service.render_rgba(scene).tobytes())
        with self.assertRaisesRegex(ValueError,'raster'): create_scene_service().render_rgba(scene)
        for bad in (Scene(0,10,()), Scene(10,10,(Rectangle(float('nan'),0,1,1,'#fff'),)),
                    Scene(10,10,(Text(0,0,'x','#fff',anchor='bogus'),))):
            with self.assertRaises(ValueError): service.layout(bad)
        data=BytesIO();PILImage.new('RGBA',(2,2),'red').save(data,format='PNG')
        service.layout(Scene(10,10,(Image(0,0,2,2,data.getvalue()),)))
        damaged=bytearray(data.getvalue());damaged[-1]^=1
        with self.assertRaisesRegex(ValueError,'items.*image'): service.layout(Scene(10,10,(Image(0,0,2,2,bytes(damaged)),)))
        class Small(ChartConfig):
            def get_scene_limits(self): return SceneLimits(max_nodes=1)
        with self.assertRaisesRegex(ValueError,'budget'): create_scene_service(Small).layout(Scene(10,10,(Group((Text(0,0,'x','#fff'),)),)))

    def test_snapshot_reset_and_diagnostics(self):
        service=get_injector(ChartConfig).inject(NeoStudioSceneService)
        document={'canvas':{'width':200,'height':100},'nodes':[{'id':'label','type':'text','text':'Base','font_size':20}]}
        base=service.layout(document)
        changed=service.layout(document,state={'label':{'text':'Changed','font_weight':700}})
        self.assertNotEqual(base,changed);self.assertEqual(base,service.layout(document,state={}))
        for node in ({'rotation':90},{'max_width':100},{'font':'missing'},{'font_size':-1}):
            bad=document|{'nodes':[document['nodes'][0]|node]}
            with self.subTest(node=node),self.assertRaisesRegex(ValueError,'label'): service.layout(bad)
        with self.assertRaisesRegex(ValueError,'unknown'): service.layout(document,state={'missing':{}})
        with self.assertRaisesRegex(ValueError,'unique'): service.layout(document|{'nodes':document['nodes']*2})


    def test_viewport_scrollbar_inherits_opacity(self):
        service = get_injector(PillowChartConfig).inject(NeoStudioSceneService)
        for opacity in (0, .5):
            document = {'canvas': {'width': 100, 'height': 100}, 'nodes': [
                {'id': 'g', 'type': 'group', 'opacity': opacity,
                 'viewport': {'width': 80, 'height': 80, 'content_height': 160,
                              'scrollbar': {'width': 10}}, 'children': []}]}
            image = create_scene_service(PillowChartConfig).render_rgba(service.layout(document))
            self.assertAlmostEqual(image.getpixel((75, 30))[3], round(255*opacity), delta=1)
