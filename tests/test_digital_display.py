"""Content measurement and resolved screen-anchor acceptance fixtures."""
import unittest
from io import BytesIO
from PIL import Image
from pyiv import get_injector
from unchartable import (SevenSegmentDisplay, ScreenPointer, ScreenCaret, WidgetSkin,
    AquaSkin, ChartConfig, PillowChartConfig, Figure, render, create_figure_service, NeoStudioSceneService)
from unchartable.components import LayoutContext


class DigitalDisplayTests(unittest.TestCase):
    def test_content_sizes_styles_and_outputs(self):
        for skin in (WidgetSkin(),AquaSkin()):
            class Config(ChartConfig):
                def get_widget_skin(self): return skin
            service=create_figure_service(Config)
            ctx=LayoutContext(service.renderer,service.chart_layout,skin,service.graphs)
            for text,suffix,height in (('5:59','AM',80),('6:00','AM',80),('-12.5','V',40),('+1','',120)):
                model=SevenSegmentDisplay(text,suffix,height,min(5,height/8),3)
                w,h=model.measure(ctx)
                self.assertEqual(h,height)
                self.assertGreater(w,0)
                with self.assertRaises(ValueError): model.arrange(ctx,w-1,h)
                for config in (Config,PillowChartConfig):
                    image=render(Figure(model,600,200,padding=10),config=config)
                    if config==PillowChartConfig:
                        pixels=Image.open(BytesIO(image.data));self.assertEqual(pixels.getpixel((599,199))[3],0)
            self.assertEqual(SevenSegmentDisplay('5:59','AM').measure(ctx),SevenSegmentDisplay('6:00','AM').measure(ctx))
        with self.assertRaises(ValueError): SevenSegmentDisplay('HELLO')

    def test_pointer_and_caret_anchor_scaling(self):
        for size in (1,2.5):
            pointer=ScreenPointer(scale=size);caret=ScreenCaret(scale=size)
            self.assertEqual(pointer.geometry(WidgetSkin(),100,70)[0].points[0],(100,70))
            self.assertEqual(caret.bounds(100,70),(100-size,70,2*size,24*size))
            self.assertEqual(caret.hotspot,pointer.hotspot)
        service=get_injector(ChartConfig).inject(NeoStudioSceneService)
        doc={'canvas':{'width':200,'height':100},'nodes':[{'id':'p','type':'pointer','x':50,'y':20},{'id':'c','type':'caret','x':100,'y':10,'height':32}]}
        base=service.layout(doc); changed=service.layout(doc,state={'p':{'x':70,'scale':2}})
        self.assertEqual(base.items[0].children[0].points[0],(0,0))
        self.assertEqual(changed.items[0].x,70)
        self.assertEqual(service.layout(doc),base)
        for c in (ChartConfig,PillowChartConfig): self.assertTrue(render(base,config=c).data)
