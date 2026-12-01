import unittest
from dataclasses import replace
from unchartable import SchematicStyle, WidgetSkin, FuseConnectionSkin, QuarterInchCableSkin, ConnectionStyle


class ConnectionPaletteTests(unittest.TestCase):
    def test_widget_accent_is_inherited(self):
        skin=WidgetSkin(accent='#008866')
        self.assertEqual(skin.schematic_style().connection_palette.cable,'#008866')

    def test_all_decorative_paint_comes_from_palette(self):
        paint=SchematicStyle(foreground='#f3deba',background='#18202b',accent='#de714a')
        allowed=set(vars(paint.connection_palette).values())|{paint.background}
        for skin in (FuseConnectionSkin(),QuarterInchCableSkin()):
            nodes=skin.geometry(((40,80),(300,80)),ConnectionStyle.ELECTRICAL,paint)+skin.node_overlay(((40,80),(300,80)),ConnectionStyle.ELECTRICAL,paint)
            for node in nodes:
                for name in ('fill','stroke'):
                    color=getattr(node,name,None)
                    if color:self.assertIn(color,allowed)

    def test_palette_and_individual_overrides(self):
        paint=SchematicStyle()
        palette=replace(paint.connection_palette,cable='#00aa55')
        themed=replace(paint,connection_colors=palette)
        nodes=QuarterInchCableSkin().geometry(((0,50),(200,50)),ConnectionStyle.ELECTRICAL,themed)
        self.assertTrue(any(getattr(n,'stroke',None)=='#00aa55' for n in nodes))
        nodes=QuarterInchCableSkin(cable='#ee4499').geometry(((0,50),(200,50)),ConnectionStyle.ELECTRICAL,themed)
        self.assertTrue(any(getattr(n,'stroke',None)=='#ee4499' for n in nodes))
