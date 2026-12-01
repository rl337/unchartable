import io
import unittest
from pyiv import get_injector
from PIL import Image as PILImage
import resvg_py
from unchartable import *
from unchartable.components import LayoutContext
from unchartable.scene import Group


class CompositionLayoutTests(unittest.TestCase):
    def test_measured_text_and_grid(self):
        service=get_injector(ChartConfig).inject(FigureService)
        context=LayoutContext(service.renderer,service.chart_layout,service.skin)
        content=MeasuredColumn((TextBlock('One two three four five six seven'),RichText((Span('Caption\n'),Span('Code 123',family='monospace',color='#aa3300')))))
        width, height=content.measure(context,160)
        items=content.arrange(context,width,height)
        self.assertEqual(items[-1].y+items[-1].clip[3],height)
        with self.assertRaises(ValueError): content.arrange(context,width,height-1)
        grid=Grid((TextBlock('A'),TextBlock('B'),TextBlock('C')),columns=2,gap=3)
        nodes=grid.arrange(context,201,101)
        self.assertEqual(nodes[1].x+nodes[1].clip[2],201)
        self.assertEqual(nodes[2].y+nodes[2].clip[3],101)
        self.assertEqual(nodes[0].clip[2],nodes[2].clip[2])

    def test_embedded_image_and_curves_both_renderers(self):
        source=PILImage.new('RGBA',(20,10),'#e03020'); stream=io.BytesIO();source.save(stream,format='PNG')
        path=Path((('M',5,5),('C',5,50,95,50,95,5),('L',95,95),('Q',50,60,5,95),('Z',)),fill='#2050c0')
        content=Grid((ImageView(stream.getvalue()),PathView((path,),100,100)),columns=2)
        images=[]
        for config in (ChartConfig,PillowChartConfig):
            result=get_injector(config).inject(FigureService).render(Figure(content,440,240,'#ffffff',20))
            if result.media_type=='image/svg+xml':
                self.assertIn(b'data:image/png;base64,',result.data)
                data=resvg_py.svg_to_bytes(svg_string=result.data.decode(),skip_system_fonts=True)
            else: data=result.data
            images.append(PILImage.open(io.BytesIO(data)).convert('RGB'))
        for image in images:
            self.assertEqual(image.getpixel((100,120)),(224,48,32))
            self.assertEqual(image.getpixel((320,120)),(32,80,192))
            self.assertEqual(image.getpixel((100,30)),(255,255,255))

    def test_invalid_composition(self):
        for make in (lambda: Grid((),2),lambda: Sized(TextBlock('x'),0),lambda: Path(((),)),
                     lambda: Path((('M',0,0),('C',1,2))),lambda: ImageView(b'not a PNG')):
            with self.subTest(make=make),self.assertRaises(ValueError):make()
