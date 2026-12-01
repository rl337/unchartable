import unittest
from pyiv import get_injector
from unchartable import (BombNodeShape, DirectedGraph, GraphNode, GraphPort, GraphEdge,
                         Figure, FigureService, ChartConfig, PillowChartConfig, FuseConnectionSkin)


class NodeShapeTests(unittest.TestCase):
    def test_round_ports_follow_circumference(self):
        shape=BombNodeShape()
        w,h=shape.measure(100,30,4)
        self.assertEqual(w,h)
        for direction in ('in','out'):
            for index in range(4):
                x,y=shape.anchor(w,h,direction,index,4)
                self.assertAlmostEqual((x-w/2)**2+(y-h/2)**2,(w/2)**2)

    def test_bomb_shapes_both_renderers_with_fuse(self):
        for rounded in (False,True):
            graph=DirectedGraph((GraphNode('a','Trigger',(GraphPort('out','out'),)),
                                 GraphNode('b','Release',(GraphPort('in','in'),),shape=BombNodeShape(rounded))),
                                (GraphEdge('a','out','b','in'),))
            for base in (ChartConfig,PillowChartConfig):
                class Config(base):
                    def get_connection_skin(self):return FuseConnectionSkin()
                service=get_injector(Config).inject(FigureService)
                self.assertTrue(service.render(Figure(graph,800,450)).data)

    def test_bad_shape(self):
        with self.assertRaises(ValueError):BombNodeShape(rounded_rectangle='yes')
        with self.assertRaises(ValueError):GraphNode('x','X',shape='bomb')
