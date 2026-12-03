"""Relationship direction, role validation, groups and region geometry."""
from dataclasses import replace
import unittest
from unchartable import (TypedDiagram, DiagramNode as N, DiagramEdge as E, DiagramGroup,
    DiagramRegion, render, Figure, create_figure_service, ChartConfig, PillowChartConfig)
from unchartable.typed_diagram_layout import plan_typed, relationship_geometry
from unchartable.scene import Polyline


def examples():
    yield 'hierarchy',TypedDiagram((N('base','Base',abstract=True,fields=('name: str',)),N('child','Child',methods=('run(): bool',))), (E('child','base','inheritance'),))
    yield 'injection',TypedDiagram((N('contract','Store','interface'),N('provider','Factory','provider',scope='singleton',qualifier='main'),N('impl','MemoryStore')), (E('contract','provider','binding'),E('provider','impl','provision')),kind='injection')
    yield 'signal',TypedDiagram((N('a','Instrument','source'),N('b','Output','output'),N('view','Meter','display')), (E('a','b','signal'),E('b','view','observation')),kind='signal')
    yield 'grouped',TypedDiagram((N('a','Start','terminator'),N('b','Check','decision')), (E('a','b','flow'),),kind='flow',groups=(DiagramGroup('g','Workflow',('a','b')),))
    for layout in ('paired','radial'):
        yield layout,TypedDiagram((N('a','First','process'),N('b','Second','input')),(),kind='flow',regions=(DiagramRegion('left','Inside',('a',)),DiagramRegion('right','Outside',('b',),label_angle=15)),region_layout=layout)


class TypedDiagramTests(unittest.TestCase):
    def test_families_and_backends(self):
        layout=create_figure_service().graphs
        for name,model in examples():
            with self.subTest(name=name):
                boxes,routes,boundaries,labels=plan_typed(model,layout,1232,752)
                self.assertEqual(len(boxes),len(model.nodes))
                for config in (ChartConfig,PillowChartConfig): self.assertTrue(render(model,config=config).data)
                if name=='hierarchy':
                    self.assertGreater(boxes['child'][0],boxes['base'][0])
                    self.assertGreater(routes[0][0][0],routes[0][-1][0])
                if model.regions: self.assertEqual(len(labels),2)

    def test_roles_and_document_kind_fail_explicitly(self):
        cases=(lambda:TypedDiagram((N('p','Provider','provider'),)),
               lambda:TypedDiagram((N('a','A'),N('b','B')),(E('a','b','implementation'),)),
               lambda:TypedDiagram((N('a','A','source'),N('v','View','display')),(E('a','v','signal'),),kind='signal'),
               lambda:TypedDiagram((N('a','A','source'),N('v','View','display')),(),kind='signal'),
               lambda:TypedDiagram((N('a','A','source'),N('v','View','display')),(E('a','v','observation'),E('v','a','signal')),kind='signal'))
        for case in cases:
            with self.assertRaises(ValueError): case()

    def test_hollow_triangle_and_source_diamond(self):
        paint=create_figure_service().skin.schematic_style()
        for points in (((0,0),(100,0)),((100,0),(0,0))):
            triangle=relationship_geometry(points,'inheritance',paint)[0]
            self.assertIsNone(triangle.fill);self.assertIn(points[-1],triangle.points)
            diamond=relationship_geometry(points,'composition',paint)[0]
            self.assertEqual(diamond.points[0],points[0]);self.assertEqual(diamond.fill,paint.foreground)

    def test_region_membership_and_layout_bounds(self):
        nodes=(N('a','A','process'),N('b','B','process'))
        with self.assertRaises(ValueError): TypedDiagram(nodes,kind='flow',regions=(DiagramRegion('r','R',('a',)),DiagramRegion('s','S',('a',))))
        for count in range(2,7):
            nodes=tuple(N(str(i),f'N{i}','process') for i in range(count))
            regions=tuple(DiagramRegion('r'+str(i),f'Region {i}',(str(i),)) for i in range(count))
            for mode in ('paired','radial'):
                model=TypedDiagram(nodes,kind='flow',regions=regions,region_layout=mode)
                self.assertTrue(render(Figure(model,1800,1800)).data)

    def test_vertical_relationship_label_has_clear_space(self):
        model=TypedDiagram((N('a','A','process',position=(100,100)),N('b','B','process',position=(100,400))), (E('a','b','flow'),), kind='flow')
        for config in (ChartConfig,PillowChartConfig): self.assertTrue(render(model,config=config).data)

    def test_parallelogram_routes_touch_visible_edges(self):
        model=TypedDiagram((N('a','A','input'),N('b','B','input')),(E('a','b','flow'),),kind='flow')
        boxes,routes,_,_=plan_typed(model,create_figure_service().graphs,1000,600)
        self.assertEqual(routes[0][0][0],boxes['a'][0]+boxes['a'][2]-9)
        self.assertEqual(routes[0][-1][0],boxes['b'][0]+9)

    def test_document_adapter_preserves_roles_and_rejects_unknown_properties(self):
        from unchartable import socials_diagram
        doc={'chartType':'signal-flow','nodes':[{'id':'a','signalRole':'source'},{'id':'v','signalRole':'visualization','shape':'parallelogram'}], 'edges':[{'source':'a','target':'v','relation':'observation'}]}
        model=socials_diagram(doc)
        self.assertEqual(model.nodes[1].kind,'display');self.assertEqual(model.nodes[1].shape,'input')
        self.assertTrue(render(model).data)
        with self.assertRaises(ValueError): socials_diagram(doc|{'unknown':True})
        with self.assertRaises(ValueError): socials_diagram(doc|{'regionLayout':{'mode':'paired'}})
