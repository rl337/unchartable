import io
import unittest
from xml.etree import ElementTree as ET
from pyiv import get_injector
from PIL import Image
from unchartable import *
from unchartable.scene import Path, Text, Group, Scene


class SchematicStyleTests(unittest.TestCase):
    def test_all_original_symbols_keep_geometry_and_fill_intent(self):
        symbols=SchematicSymbols()
        light=SchematicStyle(stroke_width=1)
        dark=SchematicStyle(foreground='#f5dc90',background='#141c30',border='#708090',stroke_width=3)
        for name in symbols.ids:
            with self.subTest(symbol=name):
                first=symbols.geometry(name,style=light);second=symbols.geometry(name,style=dark)
                for a,b in zip(first,second):
                    if isinstance(a,Path):
                        self.assertEqual(a.commands,b.commands)
                        self.assertEqual(a.fill is None,b.fill is None)
                        self.assertEqual(a.stroke is None,b.stroke is None)
                        self.assertEqual(b.width,3)
                        if b.fill:self.assertEqual(b.fill,dark.foreground)
                        if b.stroke:self.assertEqual(b.stroke,dark.foreground)
                    else:self.assertEqual(b.fill,dark.foreground)

    def test_skin_hook_reaches_svg_and_pillow(self):
        class Dark(WidgetSkin):
            def schematic_style(self):
                return SchematicStyle('#f5dc90','#141c30','#708090',3,2)
        graph=DirectedGraph((GraphNode('osc','Oscillator',symbol='generator-square'),),())
        for base in (ChartConfig,PillowChartConfig):
            class Config(base):
                def get_widget_skin(self):return Dark()
            service=get_injector(Config).inject(FigureService)
            scene=service.graphs.build(graph,400,320)
            glyph=next(n for n in scene.items if isinstance(n,Group))
            self.assertTrue(all(p.width==3 for p in glyph.children if isinstance(p,Path)))
            result=service.renderer.render(scene)
            if result.media_type=='image/svg+xml':
                root=ET.fromstring(result.data)
                paths=[p for p in root.findall('.//{*}path') if p.get('stroke')=='#f5dc90']
                self.assertTrue(paths);self.assertTrue(all(p.get('stroke-width')=='3' for p in paths))
            else:
                im=Image.open(io.BytesIO(result.data)).convert('RGB')
                self.assertEqual(im.getpixel((390,310)),(20,28,48))
                self.assertGreater(sum(max(abs(a-b) for a,b in zip(pixel,(245,220,144)))<16 for pixel in im.getdata()),100)

    def test_invalid_widths(self):
        for value in (0,-1,float('nan'),float('inf'),True,10):
            with self.subTest(value=value),self.assertRaises(ValueError):SchematicStyle(stroke_width=value)
