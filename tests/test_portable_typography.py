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


class TypographyAcceptance(unittest.TestCase):
    def test_ink_metrics_styles_and_backends(self):
        services=[create_scene_service(c) for c in (ChartConfig,PillowChartConfig)]
        for family in ('sans-serif','monospace'):
            for weight,style in ((400,'normal'),(700,'normal'),(400,'italic')):
                for value in ('Hello','gyp','e\u0301','','   '):
                    with self.subTest(family=family,weight=weight,style=style,text=value):
                        run=services[0].text.shape(value,30,family,weight=weight,style=style)
                        self.assertGreater(run.line_height,0)
                        self.assertEqual(run,services[1].text.shape(value,30,family,weight=weight,style=style))
                        pen=BoundsPen(None);run.draw(pen,0,run.top)
                        if value.strip():
                            self.assertIsNotNone(run.ink_bounds)
                            for a,b in zip(pen.bounds,run.ink_bounds): self.assertAlmostEqual(a,b,delta=.02)
                        else: self.assertIsNone(run.ink_bounds)
                        for service in services:
                            service.render(Scene(180,80,(Text(10,10,value,'#112233',30,family=family,weight=weight,style=style),)))
        normal=services[0].text.shape('Hello',30)
        bold=services[0].text.shape('Hello',30,weight=700)
        self.assertNotEqual(normal.commands,bold.commands)
        with self.assertRaisesRegex(ValueError,'single line'): services[0].text.shape('a\nb',20)


    def test_supplied_font_rejects_unavailable_weight(self):
        from unchartable import FontProvider
        layout = TextLayout(FontProvider())
        path = str(FontProvider().resolve('monospace'))
        with self.assertRaisesRegex(ValueError, 'weight 900'):
            layout.shape('Hello', 30, font_path=path, weight=900)
