"""Consumer measurement boundaries and exact decimal proposal regressions."""
from dataclasses import replace
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from unchartable import NumericValue, NumericWidget
from unchartable.numeric_contract import numeric_proposal

class ConsumerNumericTests(unittest.TestCase):
    def test_decimal_grid_and_off_grid_endpoints(self):
        self.assertEqual(numeric_proposal('0.30000000000000004',0,1,'0.1')['exact'],'0.3')
        self.assertEqual(numeric_proposal('-.15',-1,1,'.1',0)['exact'],'-0.1')
        self.assertEqual(numeric_proposal(1,0,1,'.3')['tick'],None)
        self.assertEqual(numeric_proposal('9007199254740993',0,'9007199254741000',1)['tick'],'9007199254740993')

        self.assertEqual(numeric_proposal('123456789012345678901234567890.15',0,'123456789012345678901234567891','.1')['exact'],'123456789012345678901234567890.2')

    def test_measurements_keep_raw_values_but_clamp_geometry(self):
        for raw,state,fraction in ((-80,'under',0),(6,'over',1),(None,'unavailable',None)):
            value=NumericValue(raw,-60,0,formatted='SILENCE' if raw==-80 else '6.000',range_policy='clamp')
            self.assertEqual((value.value,value.range_state,value.fraction),(raw,state,fraction))
            NumericWidget('peak',value,'meter',peak=12)
        with self.assertRaises(ValueError):NumericValue(6,-60,0)
        with self.assertRaises(ValueError):NumericWidget('input',NumericValue(6,-60,0,range_policy='clamp'),'knob')

    def test_compact_stereo_fixed_zones_and_independent_channels(self):
        calls=[]
        def art(pack,family,name,w,h,state='normal'):
            calls.append((name,w,h,state));return ()
        context=SimpleNamespace(skin_pack=SimpleNamespace(manifest=SimpleNamespace(tokens={'ink':'#ffffff'})))
        base=NumericWidget('left',NumericValue(0,-54,0,range_policy='clamp'),'segmented',orientation='vertical',segments=18,thresholds=((-54,'connected'),(-18,'running'),(-6,'failed')),show_text=False,segment_gap=1)
        with patch('unchartable.skin_widgets.symbol_items',art):
            base.arrange(context,22,80)
            states=[c[3] for c in calls if c[0]=='segment']
            self.assertEqual(states,['connected']*12+['running']*4+['failed']*2)
            calls.clear();replace(base,id='right',model=NumericValue(-30,-54,0,range_policy='clamp')).arrange(context,22,80)
            self.assertEqual(sum(c[3]!='inactive' for c in calls if c[0]=='segment'),8)
            self.assertTrue(all(w>0 and h>0 for _,w,h,_ in calls))

    def test_readout_overflow_is_explicit(self):
        context=SimpleNamespace(renderer=SimpleNamespace(measure_text=lambda text,size:len(text)*size))
        with self.assertRaisesRegex(ValueError,'requires width'):
            NumericWidget('exact',NumericValue(-3.25,-60,0,formatted='-3.250 dB')).arrange(context,48,64)

    def test_compact_indicator_missing_zero_and_disabled_are_distinct(self):
        from io import BytesIO
        from PIL import Image,ImageChops
        from unchartable import Figure,render,load_skin_pack,ChartConfig,PillowChartConfig
        pack=load_skin_pack('studio-digital');images={}
        for mode,value,state in (('readonly',0,'inactive'),('readonly',None,'unavailable'),('disabled',1,'disabled'),('readonly',1,'active')):
            widget=NumericWidget('signal',NumericValue(value,0,1),'indicator',mode=mode,show_text=False)
            calls=[]
            context=SimpleNamespace(skin_pack=pack)
            with patch('unchartable.skin_widgets.symbol_items',lambda p,f,n,w,h,s:(calls.append(s) or ())):
                nodes=widget.arrange(context,32,32)
            self.assertEqual(calls,[state]);self.assertEqual(nodes[0].opacity,.2 if state=='inactive' else 1)
            for base in (ChartConfig,PillowChartConfig):
                class Config(base):
                    def get_skin_pack(self):return pack
                data=render(Figure(widget,64,64,padding=16),config=Config).data
                if base is PillowChartConfig:images[state]=Image.open(BytesIO(data)).convert('RGB')
        self.assertIsNotNone(ImageChops.difference(images['inactive'],images['unavailable']).getbbox())
        self.assertIsNotNone(ImageChops.difference(images['active'],images['disabled']).getbbox())
