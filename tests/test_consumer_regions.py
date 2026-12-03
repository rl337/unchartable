"""Exact deployment and boundary semantics retained from consumer review."""
import json
from pathlib import Path
from dataclasses import replace
import unittest
from fontTools.pens.boundsPen import BoundsPen
from unchartable import (create_figure_service,Figure,render,ChartConfig,
    PillowChartConfig,TypedDiagram,DiagramNode,DiagramRegion)
from native_regression_models import DEPLOYMENT
from unchartable.typed_diagram_layout import plan_typed,intersects
from unchartable.connection_curves import BezierRoute
from unchartable.text_geometry import draw_text
from unchartable.scene import Circle,Path as ScenePath


def deployment():
    return json.loads((Path(__file__).parent/'fixtures/consumers/socials-deployment.json').read_text())


class ConsumerRegionTests(unittest.TestCase):
    def test_paired_dotted_divider_orientation(self):
        data=dict(chartType='whiteboard',nodes=[dict(id='a',label='A'),dict(id='b',label='B')],regions=[dict(id='one',label='One',nodes=['a']),dict(id='two',label='Two',nodes=['b'])])
        layout=create_figure_service().graphs
        for orientation,axis in (('vertical',0),('horizontal',1)):
            model=TypedDiagram((DiagramNode('a','A'),DiagramNode('b','B')),
                regions=(DiagramRegion('one','One',('a',)),DiagramRegion('two','Two',('b',))),
                region_orientation='horizontal' if axis==0 else 'vertical', boundary_style='paired-dotted')
            boxes,_,boundaries,labels=plan_typed(model,layout,1600,1000)
            self.assertLess(boxes['a'][axis],boxes['b'][axis])
            self.assertAlmostEqual(boxes['a'][1-axis],boxes['b'][1-axis])
            dots=[i for i in boundaries if isinstance(i,Circle)]
            self.assertGreater(len(dots),20)
            # Exactly two parallel dotted strokes, with distinct owner colours.
            coordinate='x' if axis==0 else 'y'
            self.assertEqual(len({round(getattr(i,coordinate),5) for i in dots}),2)
            self.assertEqual(len({i.fill for i in dots}),2)
            self.assertEqual(len(labels),2)
            split=800 if axis==0 else 512
            self.assertLess(labels[0][axis]+labels[0][axis+2],split)
            self.assertGreater(labels[1][axis],split)
        with self.assertRaises(ValueError):replace(DEPLOYMENT,boundary_style='unknown')

    def test_deployment_preserves_edges_captions_and_clearance(self):
        document=deployment();layout=create_figure_service().graphs
        for mode in ('paired','radial'):
            model=replace(DEPLOYMENT,region_layout=mode)
            for width,height in ((2400,1800),(4000,4000)):
                with self.subTest(mode=mode,width=width):
                    boxes,routes,boundaries,labels,captions=plan_typed(model,layout,width-48,height-48,with_labels=True)
                    self.assertEqual(len(routes),len(document['edges']))
                    self.assertEqual([c.text for c in captions],[e['label'] for e in document['edges']])
                    occupied=[*boxes.values(),*labels];caption_boxes=[]
                    for c in captions:
                        run=layout.renderer.text_layout.shape(c.text,c.size)
                        pen=BoundsPen(None);draw_text(run,c,pen)
                        l,t,r,b=pen.bounds;box=(l,t,r-l,b-t)
                        self.assertFalse(any(intersects(box,other) for other in occupied+caption_boxes))
                        caption_boxes.append(box)
                    for points in routes:
                        curve=BezierRoute(points,12)
                        for x,y in curve.samples[1:-1]:
                            self.assertFalse(any(l+1e-7<x<l+w-1e-7 and t+1e-7<y<t+h-1e-7 for l,t,w,h in occupied+caption_boxes))
                    self.assertTrue(any(isinstance(i,Circle) for i in boundaries))
                    for cfg in (ChartConfig,PillowChartConfig):self.assertTrue(render(Figure(model,width,height),config=cfg).data)
            self.assertEqual([(e.source,e.target,e.label) for e in model.edges],[(e['source'],e['target'],e['label']) for e in document['edges']])

    def test_native_orientation_and_outline_policy_stay_explicit(self):
        nodes=(DiagramNode('a','A'),DiagramNode('b','B'))
        regions=(DiagramRegion('one','One',('a',)),DiagramRegion('two','Two',('b',)))
        layout=create_figure_service().graphs
        for orientation,axis in (('horizontal',0),('vertical',1)):
            model=TypedDiagram(nodes,regions=regions,region_orientation=orientation)
            boxes,_,boundaries,_=plan_typed(model,layout,1600,1000)
            self.assertLess(boxes['a'][axis],boxes['b'][axis])
            self.assertTrue(any(isinstance(i,ScenePath) and i.stroke for i in boundaries))
            self.assertFalse(any(isinstance(i,Circle) for i in boundaries))

    def test_boundary_gallery_skin_matrix(self):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'examples'))
        from site_gallery import examples
        for entry in examples():
            if not entry.slug.startswith(('regional-deployment-','dotted-regions-')):continue
            for base in (ChartConfig,PillowChartConfig):
                class Config(base):
                    def get_widget_skin(self):return entry.skin
                with self.subTest(example=entry.slug,backend=base):self.assertTrue(render(entry.figure,config=Config).data)
