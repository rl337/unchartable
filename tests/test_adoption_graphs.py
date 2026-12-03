"""Retained downstream reproducers and independent graph geometry checks."""
from dataclasses import replace
import json
from pathlib import Path as FilePath
import unittest
from unchartable import *
from unchartable.typed_diagram_layout import plan_typed, intersects
from unchartable.graph_routing import clear_segment
from unchartable.layout_policy import place


def studio():
    output=GraphPort('out','out','signal')
    incoming=GraphPort('in','in','signal')
    return DirectedGraph((
        GraphNode('source','Instrument',(output,),symbol='violin'),
        GraphNode('near','Near microphone',(incoming,output),symbol='recording-mic'),
        GraphNode('far','Room microphone',(incoming,output),symbol='recording-mic'),
        GraphNode('console','Stereo console',(GraphPort('left','in','L'),GraphPort('right','in','R'),output),symbol='processor-mixer'),
        GraphNode('master','Master',(incoming,),symbol='output-speaker'),
    ),(GraphEdge('source','out','near','in',style='acoustic',label='0.5 m'),GraphEdge('source','out','far','in',style='acoustic',label='3 m'),GraphEdge('near','out','console','left',label='L'),GraphEdge('far','out','console','right',label='R'),GraphEdge('console','out','master','in',label='stereo')),title='Two microphones and a stereo console')


class GraphAdoptionTests(unittest.TestCase):
    def test_retained_issue_documents_both_sizes(self):
        fixtures=json.loads(FilePath('tests/fixtures/consumers/adoption-0.2.0-diagrams.json').read_text())
        for name,data in fixtures.items():
            model=socials_diagram(data)
            original=model.edges
            for width,height in ((1600,1000),(2400,1800)):
                with self.subTest(name=name,width=width):
                    for config in (ChartConfig,PillowChartConfig):
                        self.assertTrue(render(Figure(model,width,height),config=config).data)
            self.assertEqual(model.edges,original)

    def test_radial_groups_and_measured_group_titles(self):
        nodes=tuple(DiagramNode(x,x.upper(),kind='process') for x in 'abcd')
        model=TypedDiagram(nodes,kind='flow',groups=(DiagramGroup('g','Group',('a','c')),),regions=(DiagramRegion('r1','First',('a','b','c')),DiagramRegion('r2','Second',('d',))),region_layout='radial')
        self.assertTrue(render(Figure(model,2400,1800)).data)
        title='A very long group title that should allocate width for the measured title'
        model=TypedDiagram(nodes[:2],kind='flow',groups=(DiagramGroup('g',title,('a',)),))
        self.assertTrue(render(Figure(model,2400,1800)).data)
        with self.assertRaises(ValueError):replace(model,regions=(DiagramRegion('r1','One',('a',)),DiagramRegion('r2','Two',('b',))),groups=(DiagramGroup('g','Cross',('a','b')),))

    def test_directions_network_and_limits(self):
        names=['a','b','c'];sizes={x:(100,60) for x in names};arcs=[('a','b'),('b','c')]
        for direction in ('LR','RL','TB','BT'):
            p=place(names,sizes,arcs,GraphOptions(direction=direction))
            axis=0 if direction in ('LR','RL') else 1
            self.assertEqual(p['a'][axis]<p['c'][axis],direction in ('LR','TB'))
        names=list(map(str,range(20)));sizes={x:(100,60) for x in names}
        options=GraphOptions(algorithm='network',seed=5)
        a=place(names,sizes,[],options)
        self.assertEqual(a,place(names,sizes,[],options))
        self.assertNotEqual(a,place(names,sizes,[],replace(options,seed=6)))
        for i,n in enumerate(names):
            for m in names[:i]:self.assertFalse(intersects((*a[n],*sizes[n]),(*a[m],*sizes[m])))
        class Limited(ChartConfig):
            def get_graph_options(self):return GraphOptions(max_nodes=2)
        with self.assertRaisesRegex(ValueError,'configured'):render(Figure(studio(),1900,1450),config=Limited)
        with self.assertRaises(ValueError):GraphOptions(iterations=201)
        with self.assertRaises(ValueError):TypedDiagram(tuple(DiagramNode(str(i),'Node') for i in range(61)))
        with self.assertRaises(ValueError):TypedDiagram((DiagramNode('a','A'),DiagramNode('b','B')),(DiagramEdge('a','b','inheritance'),DiagramEdge('b','a','inheritance')))

    def test_studio_plan_and_custom_anchors(self):
        model=studio();layout=create_figure_service().graphs
        plan=layout.plan(model,1900,1450)
        self.assertEqual(len(plan.labels),5)
        self.assertEqual(plan.edge_ids,tuple((e.source,e.source_port,e.target,e.target_port) for e in model.edges))
        for _,_,box in plan.labels:
            self.assertFalse(any(intersects(box,b[1:]) for b in plan.boxes))
            self.assertTrue(all(clear_segment(a,b,(box,)) for points in plan.routes for a,b in zip(points,points[1:])))
        self.assertLessEqual(plan.extent[0],1900);self.assertLessEqual(plan.extent[1],1450)
        for cfg in (ChartConfig,PillowChartConfig):self.assertTrue(render(Figure(model,1900,1450),config=cfg).data)
        graph=DirectedGraph((GraphNode('a','A',(GraphPort('out','out',anchor=(.5,1)),),shape=BombNodeShape(rounded_rectangle=True)),GraphNode('b','B',(GraphPort('in','in',anchor=(.5,0)),),shape=BombNodeShape(rounded_rectangle=True))),(GraphEdge('a','out','b','in'),),direction='TB')
        plan=layout.plan(graph,1000,1000);anchors=dict(plan.anchors)
        for node,x,y,w,h in plan.boxes:
            self.assertEqual(anchors[(node,'out' if node=='a' else 'in')],(x+w/2,y+h if node=='a' else y))
        self.assertTrue(layout.build(graph,1000,1000))

    def test_sixty_nodes_one_twenty_edges(self):
        nodes=tuple(DiagramNode(str(i),f'N{i}') for i in range(60))
        edges=tuple(DiagramEdge(str(i),str((i+d)%60)) for i in range(60) for d in (1,7))
        model=TypedDiagram(nodes,edges,layout='network',show_relation_labels=False)
        layout=create_figure_service().graphs
        boxes,_,_,_=plan_typed(model,layout,4000,4000)
        self.assertEqual(len(boxes),60)
        self.assertTrue(render(Figure(model,4000,4000)).data)

    def test_group_member_direction_permutations(self):
        nodes=tuple(DiagramNode(x,x.upper(),kind='process') for x in 'abcd')
        for direction in ('LR','RL','TB','BT'):
            model=TypedDiagram(nodes,(DiagramEdge('a','b','flow'),),kind='flow',groups=(DiagramGroup('g','Group',('a','b')),),direction=direction)
            boxes,*_=plan_typed(model,create_figure_service().graphs,2000,2000)
            axis=0 if direction in ('LR','RL') else 1
            self.assertEqual(boxes['a'][axis]<boxes['b'][axis],direction in ('LR','TB'))
