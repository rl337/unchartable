from dataclasses import replace
import io
import unittest
from types import SimpleNamespace as Record
from pyiv import get_injector
from PIL import Image
import resvg_py
from unchartable import *
from unchartable.graph_routing import clear_segment
from unchartable.scene import Group, Scene


def fixture():
    return DirectedGraph((
        GraphNode('a','Source',(GraphPort('out','out',kind='audio'),),'generator-sine'),
        GraphNode('b','Filter',(GraphPort('in','in',kind='audio'),GraphPort('out','out',kind='audio')),'internal-filter'),
        GraphNode('c','Output',(GraphPort('in','in',kind='audio'),),'output-speaker'),
    ),(GraphEdge('a','out','b','in'),GraphEdge('b','out','c','in')),'Signal path')


class DirectedGraphTests(unittest.TestCase):
    def test_routing_and_rendering(self):
        for config in (ChartConfig,PillowChartConfig):
            service=get_injector(config).inject(FigureService);graph=fixture()
            plan=service.graphs.plan(graph,1000,500)
            anchors=dict(plan.anchors)
            for edge,route in zip(graph.edges,plan.routes):
                self.assertEqual(route[0],anchors[(edge.source,edge.source_port)])
                self.assertEqual(route[-1],anchors[(edge.target,edge.target_port)])
                for a,b in zip(route,route[1:]):
                    self.assertTrue(clear_segment(a,b,tuple(box[1:] for box in plan.boxes)))
            result=service.render(Figure(graph,1040,540))
            png=resvg_py.svg_to_bytes(svg_string=result.data.decode(),skip_system_fonts=True) if result.media_type=='image/svg+xml' else result.data
            image=Image.open(io.BytesIO(png));self.assertEqual(image.size,(1040,540))
            self.assertGreater(len(image.getcolors(1000000)),3)

    def test_all_symbols_both_backends(self):
        symbols=SchematicSymbols();self.assertEqual(len(symbols.ids),53)
        self.assertEqual(symbols.resolve('cello'),'instrument-bowed-strings')
        scene=Scene(640,640,tuple(Group(symbols.geometry(name,'#202638'),(i%8)*80,(i//8)*80) for i,name in enumerate(symbols.ids)))
        for config in (ChartConfig,PillowChartConfig):
            renderer=get_injector(config).inject(FigureService).renderer
            result=renderer.render(scene)
            if result.media_type=='image/svg+xml':
                self.assertNotIn(b'<text',result.data)
                Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=result.data.decode(),skip_system_fonts=True))).load()
            else:Image.open(io.BytesIO(result.data)).load()
        with self.assertRaises(ValueError):symbols.resolve('unknown-device')

    def test_invalid_topology(self):
        graph=fixture()
        for edges in ((GraphEdge('a','missing','b','in'),),(GraphEdge('b','in','c','in'),),graph.edges+graph.edges[:1],
                      graph.edges+(GraphEdge('a','out','c','in'),)):
            with self.subTest(edges=edges),self.assertRaises(ValueError):replace(graph,edges=edges)
        with self.assertRaises(ValueError):replace(graph,nodes=graph.nodes+graph.nodes[:1])
        bad=replace(graph.nodes[1],ports=(GraphPort('in','in',kind='control'),GraphPort('out','out',kind='audio')))
        with self.assertRaises(ValueError):replace(graph,nodes=(graph.nodes[0],bad,graph.nodes[2]))

    def test_feedback_explicit_layout(self):
        ports=(GraphPort('in','in'),GraphPort('out','out'))
        graph=DirectedGraph((GraphNode('a','A',ports),GraphNode('b','B',ports)),(GraphEdge('a','out','b','in'),GraphEdge('b','out','a','in')))
        layout=get_injector(ChartConfig).inject(GraphLayout)
        with self.assertRaises(ValueError):layout.plan(graph,1000,600)
        graph=replace(graph,nodes=(replace(graph.nodes[0],position=(80,100)),replace(graph.nodes[1],position=(450,300))))
        plan=layout.plan(graph,1000,600)
        for route in plan.routes:
            for a,b in zip(route,route[1:]):self.assertTrue(clear_segment(a,b,tuple(box[1:] for box in plan.boxes)))
        self.assertTrue(layout.build(graph,1000,600))
        with self.assertRaises(ValueError):layout.plan(fixture(),300,200)

    def test_connection_styles_are_distinct(self):
        layout=get_injector(ChartConfig).inject(GraphLayout)
        results=[]
        for style in ConnectionStyle:
            graph=fixture();graph=replace(graph,edges=tuple(replace(e,style=style) for e in graph.edges))
            results.append(layout.build(graph,1000,500).items)
        self.assertEqual(len({repr(items) for items in results}),6)

    def test_structural_submediant_adapter_preserves_endpoints(self):
        port=lambda name,direction:Record(id=name,direction=direction,kind='audio',summing=False)
        endpoint=lambda child,port:Record(child=child,port=port)
        component=Record(id='instrument',label='Instrument',ports=(port('out','out'),),
                         children=(Record(id='osc',label='Oscillator',ports=(port('out','out'),)),),
                         connections=(Record(source=endpoint('osc','out'),target=endpoint(None,'out')),))
        graph=component_graph(component,symbols={'osc':'generator-sine'})
        self.assertEqual(graph.edges,(GraphEdge('osc','out','@outputs','out'),))
        self.assertEqual(next(n for n in graph.nodes if n.id=='osc').reference,'instrument/osc')
        with self.assertRaises(ValueError):component_graph(component,symbols={'fake':'generator-sine'})

    def test_studio_projection_preserves_acoustic_and_electrical_routes(self):
        endpoint=lambda device,port:Record(device=device,port=port)
        port=lambda id,direction,summing=False:Record(id=id,direction=direction,kind='audio',summing=summing)
        source=Record(id='cello',label='Cello',KIND='cello',component=Record(ports=(port('out','out'),)))
        arrival=Record(id='near',source=endpoint('cello','out'))
        microphone=Record(id='mic',label='Close mic',KIND='microphone',arrivals=(arrival,),
                          component=Record(ports=(port('near','in'),port('out','out'))))
        mixer=Record(id='mix',label='Console',KIND='stereo-mixer',component=Record(ports=(port('in','in'),port('out','out'))))
        acoustic=Record(source=endpoint('cello','out'),target=endpoint('mic','near'))
        cable=Record(source=endpoint('mic','out'),target=endpoint('mix','in'))
        studio=Record(id='session',devices=(source,microphone,mixer),routing=(acoustic,cable))
        # The adapter asks the target component for the declared input type.
        microphone.component.port=lambda id:next(p for p in microphone.component.ports if p.id==id)
        mixer.component.port=lambda id:next(p for p in mixer.component.ports if p.id==id)
        graph=studio_graph(studio)
        self.assertEqual(tuple(e.style for e in graph.edges),(ConnectionStyle.ACOUSTIC,ConnectionStyle.ELECTRICAL))
        self.assertEqual(tuple(n.symbol for n in graph.nodes),('instrument-bowed-strings','recording-mic','processor-mixer'))
        self.assertEqual(graph.nodes[0].reference,'session/cello')
        self.assertTrue(create_chart_service().renderer.render(get_injector(ChartConfig).inject(FigureService).graphs.build(graph,1000,500)).data)
        with self.assertRaises(ValueError):studio_graph(studio,symbols={'missing':'recording-mic'})

    def test_route_avoids_unconnected_obstacle(self):
        graph=fixture()
        graph=replace(graph,nodes=(replace(graph.nodes[0],position=(40,80)),
                                  replace(graph.nodes[1],position=(340,100)),
                                  replace(graph.nodes[2],position=(650,80))),
                      edges=(GraphEdge('a','out','c','in'),))
        layout=get_injector(ChartConfig).inject(GraphLayout)
        plan=layout.plan(graph,1000,500)
        self.assertGreater(len(plan.routes[0]),4)
        for a,b in zip(plan.routes[0],plan.routes[0][1:]):
            self.assertTrue(clear_segment(a,b,tuple(box[1:] for box in plan.boxes)))

    def test_line_style_geometry(self):
        from unchartable.graph_layout import styled_line
        points=((0,0),(100,0))
        self.assertEqual(len(styled_line(points,ConnectionStyle.ELECTRICAL,'#000000','#ffffff')),1)
        self.assertEqual(len(styled_line(points,ConnectionStyle.RECORDED,'#000000','#ffffff')),2)
        self.assertGreater(len(styled_line(points,ConnectionStyle.ACOUSTIC,'#000000','#ffffff')),8)
        self.assertEqual(styled_line(points,ConnectionStyle.BUS,'#000000','#ffffff')[0].width,3.5)
