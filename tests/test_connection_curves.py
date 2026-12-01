import unittest
from unchartable.connection_curves import BezierRoute


class ConnectionCurveTests(unittest.TestCase):
    def test_bends_are_quadratic_and_endpoints_unchanged(self):
        curve=BezierRoute(((0,0),(100,0),(100,80),(200,80)))
        commands=curve.commands(curve.pieces)
        self.assertEqual(commands[0],('M',0,0))
        self.assertEqual(commands[-1],('L',200,80))
        self.assertEqual(sum(c[0]=='Q' for c in commands),2)
        self.assertLess(curve.length,280)
        before,after=curve.split(.5)
        self.assertEqual(before[-1][-2:],after[0][-2:])
        self.assertEqual(after[-1][-2:],(200,80))

    def test_short_segments_bound_the_corner(self):
        curve=BezierRoute(((0,0),(10,0),(10,4),(30,4)))
        for piece in curve.pieces:
            for x,y in piece:
                self.assertTrue(0<=x<=30 and 0<=y<=4)
        self.assertEqual(curve.split(0)[0][-1][-2:],(0,0))
        self.assertEqual(curve.split(1)[1][-1][-2:],(30,4))
