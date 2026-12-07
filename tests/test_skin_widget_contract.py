"""External desktop/instrument profile: real artwork, values and both backends."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unchartable import (SkinPackConfig,bake_desktop_skin_pack,load_skin_pack,NumericValue,NumericWidget,
    SkinSymbol,SkinControl,ChoiceValue,SkinPanel,Figure,ChartConfig,PillowChartConfig,render,SkinPackError)
from unchartable.skin_pack import load_packaged_skin_pack
from unchartable.skin_pack.instantiate import instantiate_chrome_button

class WidgetContractTests(unittest.TestCase):
    def test_all_parts_render_in_both_backends(self):
        for id in ('studio-digital','studio-analogue','benthic','skittles','watercolor','dusk','neostudio-macos','neostudio-linux','neostudio-vscode','neostudio-lm-studio'):
            pack=load_packaged_skin_pack(id)
            for base in (ChartConfig,PillowChartConfig):
                class Config(base):
                    def get_skin_pack(self):return pack
                for family,entries in pack.manifest.families.items():
                    for name in entries:
                        with self.subTest(pack=id,backend=base.__name__,part=name):
                            image=render(Figure(SkinSymbol(family,name),320,220,padding=0),config=Config)
                            self.assertGreater(len(image.data),100)

    def test_numeric_semantics_survive_appearance(self):
        value=NumericValue(-3.25,-20,20,.25,'dB','-3.250')
        before=copy.deepcopy(value)
        for id in ('studio-digital','studio-analogue'):
            class Config(PillowChartConfig):
                def get_skin_pack(self):return load_packaged_skin_pack(id)
            for presentation in ('field','stepper','slider','knob','meter','segmented','gauge','indicator'):
                for orientation in ('horizontal','vertical'):
                    image=render(Figure(NumericWidget('gain',value,presentation,'Gain',orientation=orientation),240,220),config=Config)
                    self.assertEqual(image.media_type,'image/png')
        self.assertEqual(value,before)
        self.assertEqual(value.text,'-3.250 dB')
        self.assertIsNone(NumericValue(None,0,1).fraction)
        self.assertAlmostEqual(NumericValue(10,1,100,mapping='log').fraction,.5)
        for args in ((float('nan'),0,1),(2,0,1),(0,1,1)):
            with self.assertRaises(ValueError):NumericValue(*args)

    def test_full_profile_rejects_missing_variant_and_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);bake_desktop_skin_pack(SkinPackConfig('test','#ffffff','#111111','#445566'),p)
            data=json.loads((p/'manifest.json').read_text())
            del data['families']['instrument']['knob']
            (p/'manifest.json').write_text(json.dumps(data))
            with self.assertRaisesRegex(SkinPackError,'knob'):load_skin_pack(p)

    def test_authored_symbol_opacity_transform_and_unsupported_paint(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);bake_desktop_skin_pack(SkinPackConfig('test','#ffffff','#111111','#445566'),p)
            f=p/'skin-defs.svg';original=f.read_text()
            before=instantiate_chrome_button(load_skin_pack(p),'',120,32)
            for attr,value in (('opacity','0'),('transform','translate(20 0)')):
                doc=ET.fromstring(original);node=next(n for n in doc.iter() if n.get('id')=='chrome-button');node.set(attr,value)
                f.write_text(ET.tostring(doc,encoding='unicode'))
                self.assertNotEqual(before,instantiate_chrome_button(load_skin_pack(p),'',120,32))
            f.write_text(original.replace('fill="#445566"','fill="#445566" fill-opacity="0"'))
            with self.assertRaisesRegex(SkinPackError,'fill-opacity'):load_skin_pack(p)

    def test_controls_composition_and_missing_variant_fail(self):
        class Config(ChartConfig):
            def get_skin_pack(self):return load_packaged_skin_pack('studio-digital')
        for control in (SkinControl('a','boolean',True,'Enabled'),SkinControl('b','choice',ChoiceValue((('a','Alpha'),('b','Beta')),'b')),SkinControl('c','command',label='Go')):
            self.assertIn(b'<svg',render(Figure(SkinPanel(control,'Control'),320,160),config=Config).data)
        with self.assertRaisesRegex(SkinPackError,'Missing required variant'):
            render(Figure(SkinSymbol('instrument','not-real'),320,160),config=Config)
