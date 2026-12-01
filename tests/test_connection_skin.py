import unittest
from pyiv import get_injector
from unchartable import (ChartConfig, PillowChartConfig, FigureService, Figure,
                         DirectedGraph, GraphNode, GraphPort, GraphEdge,
                         FuseConnectionSkin, SchematicStyle, ConnectionStyle)
from unchartable.connection_skin import point_at, split_route
from unchartable.scene import Path, Polyline


class ConnectionSkinTests(unittest.TestCase):
    def test_distance_follows_bends_and_duplicate_vertices(self):
        points=((0,0),(0,0),(100,0),(100,200))
        self.assertEqual(point_at(points,.5),((100,50),(0,1)))
        before,after=split_route(points,.5)
        self.assertEqual(before[-1],(100,50))
        self.assertEqual(after[0],before[-1])
        self.assertEqual(after[-1],points[-1])

    def test_completed_fuse_extinguishes_and_keeps_socket(self):
        points=((0,50),(250,50));paint=SchematicStyle()
        burning=FuseConnectionSkin(.5).geometry(points,ConnectionStyle.ELECTRICAL,paint)
        completed=FuseConnectionSkin(1).geometry(points,ConnectionStyle.ELECTRICAL,paint)
        self.assertTrue(any(isinstance(n,Path) and n.fill==paint.connection_palette.flame for n in burning))
        self.assertFalse(any(isinstance(n,Path) and n.fill==paint.connection_palette.flame for n in completed))
        self.assertTrue(any(isinstance(n,Polyline) and n.closed for n in completed))

    def test_config_hook_reaches_both_backends(self):
        graph=DirectedGraph((GraphNode('a','Source',(GraphPort('out','out'),)),
                             GraphNode('b','Destination',(GraphPort('in','in'),))),
                            (GraphEdge('a','out','b','in'),))
        for base in (ChartConfig,PillowChartConfig):
            class Config(base):
                def get_connection_skin(self):return FuseConnectionSkin(.5)
            service=get_injector(Config).inject(FigureService)
            self.assertIsInstance(service.graphs.connections,FuseConnectionSkin)
            self.assertTrue(service.render(Figure(graph,800,420)).data)

    def test_invalid_progress(self):
        for value in (-1,1.1,float('nan'),True):
            with self.subTest(value=value),self.assertRaises(ValueError):FuseConnectionSkin(value)

    def test_audio_cable_markers_and_renderers(self):
        from unchartable import QuarterInchCableSkin
        from unchartable.scene import Scene
        skin=QuarterInchCableSkin()
        for points in (((20,60),(220,60)),((220,60),(20,60)),((20,20),(20,180))):
            geometry=skin.geometry(points,ConnectionStyle.ELECTRICAL,SchematicStyle())
            markers={n.role:n for n in geometry if isinstance(n,Polyline) and n.role}
            self.assertEqual(len(markers['source-marker'].points),4)
            triangle=markers['target-marker'].points
            self.assertEqual(len(triangle),3)
            direction=(points[-1][0]-points[0][0],points[-1][1]-points[0][1])
            self.assertGreater(sum((triangle[1][i]-triangle[0][i])*direction[i] for i in (0,1)),0)
            for config in (ChartConfig,PillowChartConfig):
                renderer=get_injector(config).inject(FigureService).renderer
                self.assertTrue(renderer.render(Scene(260,220,geometry)).data)

    def test_plugged_handles_and_exposed_tips(self):
        from unchartable import QuarterInchCableSkin
        skin=QuarterInchCableSkin()
        plugs=skin.node_overlay(((50,60),(250,60)),ConnectionStyle.ELECTRICAL,SchematicStyle())
        for primitive in plugs:
            for x,y in primitive.points:
                self.assertTrue(50<=x<=75 or 225<=x<=250)
        exposed=QuarterInchCableSkin(source_plugged=False,target_plugged=False)
        loose=exposed.node_overlay(((50,60),(250,60)),ConnectionStyle.ELECTRICAL,SchematicStyle())
        self.assertEqual(len(loose),len(plugs)+4)
        self.assertEqual(skin.port_inset(),0)
        self.assertEqual(exposed.terminal_lead()-skin.terminal_lead(),10)
