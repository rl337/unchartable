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


class DensityAndAnnotationsAcceptance(unittest.TestCase):
    def test_grid_matches_independent_definition_and_highlights_do_not_change_it(self):
        points=((.2,.3),(.7,.8));nx,ny=12,8;b=.1
        expected=[]
        for j in range(ny):
            for i in range(nx):
                total=0
                for x,y in points:
                    if max(0,math.floor((x-3*b)*nx))<=i<=min(nx-1,math.ceil((x+3*b)*nx)) and max(0,math.floor((y-3*b)*ny))<=j<=min(ny-1,math.ceil((y+3*b)*ny)):
                        total+=math.exp(-.5*((((i+.5)/nx-x)/b)**2+(((j+.5)/ny-y)/b)**2))
                expected.append(total)
        peak=max(expected)
        for a,v in zip(gaussian_grid(points,b,(nx,ny)),expected): self.assertAlmostEqual(a,v/peak,places=12)
        for scale in (Scale(),Scale('log'),Scale(reverse=True),Scale('log',reverse=True)):
            chart=GaussianScatter((1,10,100),(2,20,200),x_scale=scale,y_scale=scale,groups=('A','B','A'),sizes=(1,2,4),grid_size=(12,8))
            selected=replace(chart,highlighted=('A',))
            self.assertEqual(chart.density_grid(),selected.density_grid())
            self.assertEqual(chart.displayed_points,selected.displayed_points)
            for config in (ChartConfig,PillowChartConfig): render(selected,config=config)

    def test_annotation_modes_skins_and_overflow(self):
        data={'headers':['X','Y','Group'],'rows':[[1,2,'A'],[2,3,'B'],[3,2,'A']]}
        for config in (ChartConfig,PillowChartConfig):
            service=get_injector(config).inject(SocialsChartService)
            for skin in ('skittles','benthic','watercolor','dusk'):
                for side,compact in (('left',True),('right',True),('left',False),('right',False)):
                    settings=dict(type='scatter',mode='both',x='X',y='Y',groupColumn='Group',highlightGroups=['A'],skin=skin,annotations=side,compact=compact)
                    image=service.render(data,settings)
                    self.assertTrue(image.data)
        with self.assertRaisesRegex(ValueError,'Annotation word'):
            render(AnnotatedFigure(CategoryShareRings(('A','B'),(2,3)),(FigureAnnotation('W'*200),)))
        with self.assertRaises(ValueError):
            render(Figure(AnnotatedFigure(CategoryShareRings(('A','B'),(2,3)),tuple(FigureAnnotation('note') for _ in range(100))),900,500))

    def test_adapter_highlighting_preserves_bubble_area_and_key(self):
        data={'headers':['X','Y','S','G'],'rows':[[1,2,1,'A'],[2,3,4,'B']]}
        settings=dict(type='scatter',mode='bubbles',x='X',y='Y',size='S')
        service=get_injector(ChartConfig).inject(SocialsChartService)
        before=service.layout(data,settings)
        after=service.layout(data,settings|dict(groupColumn='G',highlightGroups=['A']))
        from unchartable import Circle
        circles=lambda scene: sorted((c.x,c.y,c.radius) for c in scene.items[2].children[-1].children if isinstance(c,Circle))
        self.assertEqual(circles(before),circles(after))
        keys=[c.radius for c in after.items[1].children if isinstance(c,Circle)]
        self.assertEqual(max(keys),max(r for x,y,r in circles(after)))

    def test_density_peak_matches_scale_endpoint(self):
        from unchartable.gaussian_density import grid_png
        image = PILImage.open(BytesIO(grid_png((0., .5, 1., 0.), (2, 2), '#123456')))
        self.assertEqual(image.getpixel((0, 1)), (18, 52, 86, 255))
        self.assertEqual(image.getpixel((0, 0))[3], 0)
