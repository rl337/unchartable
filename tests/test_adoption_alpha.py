"""Opacity must not gain energy during coverage reconstruction."""
import unittest
from unchartable import Scene, Rectangle, Path, Text, Group, PillowChartConfig, create_scene_service
from unchartable.renderers.pillow_renderer import PillowOptions

class AlphaReconstructionTests(unittest.TestCase):
    def test_uniform_ink_stays_bounded(self):
        for scale in (1,2,3,4):
            class Config(PillowChartConfig):
                def get_pillow_options(self):return PillowOptions(scale=scale)
            service=create_scene_service(Config)
            for alpha in (64,128,192):
                ink=f'#00ff00{alpha:02x}'
                for primitive in (Rectangle(10,10,30,30,ink),Text(8,8,'Ag',ink,28),Path((('M',10,10),('L',45,18),('L',20,50),('Z',)),fill=ink)):
                    with self.subTest(scale=scale,alpha=alpha,kind=type(primitive).__name__):
                        image=service.render_rgba(Scene(64,64,(primitive,)))
                        self.assertLessEqual(image.getchannel('A').getextrema()[1],alpha)
                        for r,g,b,a in image.getdata():
                            if a>8:self.assertEqual((r,g,b),(0,255,0))
    def test_overlap_and_group_opacity(self):
        service=create_scene_service(PillowChartConfig)
        nodes=(Rectangle(8,8,40,40,'#00ff0080'),Rectangle(16,16,40,40,'#00ff0080'))
        image=service.render_rgba(Scene(64,64,nodes))
        self.assertAlmostEqual(image.getpixel((30,30))[3],192,delta=1)
        image=service.render_rgba(Scene(64,64,(Group(nodes,opacity=.5),)))
        self.assertAlmostEqual(image.getpixel((30,30))[3],96,delta=1)

    def test_nested_opacity_clipping_and_backgrounds(self):
        from PIL import Image
        from io import BytesIO
        for scale in (1,2,3,4):
            class Config(PillowChartConfig):
                def get_pillow_options(self):return PillowOptions(scale=scale)
            service=create_scene_service(Config)
            for background in (None,'#000000','#ffffff','#12345680'):
                items=() if background is None else (Rectangle(0,0,64,64,background),)
                nested=Group((Group((Rectangle(0,0,64,64,'#00ff0080'),),opacity=.5),),opacity=.5,clip=(8,8,32,32))
                scene=Scene(64,64,(*items,nested))
                raw=service.render_rgba(scene)
                encoded=Image.open(BytesIO(service.render(scene).data)).convert('RGBA')
                self.assertEqual(raw.tobytes(),encoded.tobytes())
                base=Image.new('RGBA',(1,1),background or '#00000000')
                expected=Image.alpha_composite(base,Image.new('RGBA',(1,1),(0,255,0,32))).getpixel((0,0))
                self.assertTrue(all(abs(a-b)<=1 for a,b in zip(raw.getpixel((20,20)),expected)))
                self.assertTrue(all(abs(a-b)<=1 for a,b in zip(raw.getpixel((50,50)),base.getpixel((0,0)))))
