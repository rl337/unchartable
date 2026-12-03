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


class DataCompatibilityAcceptance(unittest.TestCase):
    def test_observation_limits_duplicates_and_missing(self):
        for count in (1001,5000):
            chart=Chart(tuple('same' for _ in range(count)),(Series('V',tuple(None if i==5 else i%10 for i in range(count))),),kind='line',x_values=tuple(i//2 for i in range(count)))
            self.assertEqual(len(chart.x_values),count)
            self.assertEqual(chart.categories[0],chart.categories[1])
            self.assertIsNone(chart.series[0].values[5])
            render(chart)
        with self.assertRaises(ValueError): Chart(('A','A'),(Series('V',(1,2)),))
        with self.assertRaises(ValueError): Chart(tuple(map(str,range(5001))),(Series('V',(1,)*5001),))
        rows={'headers':['X','Y'],'rows':[['2026-01-02','8'],['2026-01-01','2'],['2026-01-01',''],['2026-01-01','3']]}
        chart=socials_chart(rows,dict(type='line',x='X',series=['Y'],xkind='date'))
        self.assertEqual(chart.series[0].values,(2,None,3,8))
        self.assertEqual(chart.x_values[0],chart.x_values[1])
        with self.assertRaises(ValueError): socials_chart({'headers':['X','Y'],'rows':[[str(i),1] for i in range(61)]},dict(type='bar',x='X',series=['Y']))

    def test_share_denominators_and_zero_cutout(self):
        rings=CategoryShareRings(('A','B','C'),(2,3,5),hole=0)
        self.assertEqual(rings.shares,(.2,.3,.5));self.assertEqual(rings.denominator,10)
        for config in (ChartConfig,PillowChartConfig): render(rings,config=config)
        data={'headers':['X','A','B'],'rows':[['A',2,1],['B',3,2],['C',5,3]]}
        self.assertIsInstance(socials_chart(data,dict(type='pie',mode='category-rings',x='X',y='A')),CategoryShareRings)
        render(socials_chart(data,dict(type='pie',mode='dataset-rings',x='X',series=['A','B'],cutout=0)))
        for values in ((0,0),(-1,2)):
            with self.assertRaises(ValueError): CategoryShareRings(('A','B'),values)
        with self.assertRaises(ValueError): CategoryShareRings(('A','B'),(2,3),denominator=4)
        with self.assertRaises(ValueError): render(Figure(CategoryShareRings(tuple(map(str,range(50))),(1,)*50),400,320))



    def test_ring_minimum_applies_after_visible_gaps(self):
        from unchartable.components import LayoutContext
        service=get_injector(ChartConfig).inject(SocialsChartService)
        from unchartable import WidgetSkin
        context=LayoutContext(service.renderer,service.charts,WidgetSkin())
        with self.assertRaisesRegex(ValueError,'four units'):
            CategoryShareRings(tuple('ABCDEF'),(1,)*6,hole=.89).arrange(context,900,600)
