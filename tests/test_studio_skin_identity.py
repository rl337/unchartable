"""Studio release qualification and intentional geometry distinctions."""
import json
from pathlib import Path
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unchartable import load_skin_pack,Figure,ChartConfig,PillowChartConfig,render
from unchartable.window_contract import SkinWindow,window_layout
from unchartable.skin_widgets import symbol_items
from unchartable.scene import Scene,Group
from unchartable.skin_pack.studio_bake import bake_studio_skin


def shape(name,symbol):
    pack=load_skin_pack(name)
    node=next(n for n in ET.parse(pack.defs_path).getroot().iter() if n.get('id')==symbol)
    return re.sub(r'#[0-9a-fA-F]{6}','COLOR',ET.tostring(node,encoding='unicode'))


class StudioIdentityTests(unittest.TestCase):
    def test_studio_bakes_are_reproducible(self):
        for name in ('studio-digital','studio-analogue'):
            pack=load_skin_pack(name)
            with tempfile.TemporaryDirectory() as directory:
                bake_studio_skin(name,directory)
                for file in ('manifest.json','skin-defs.svg','LICENSE'):
                    self.assertEqual((Path(directory)/file).read_bytes(),(pack.root/file).read_bytes(),(name,file))

    def test_distinct_shape_languages_survive_removing_colour(self):
        for a,b,probes in (
            ('studio-digital','studio-analogue',('instrument-knob','instrument-gauge','chrome-title_bar','instrument-dial_pointer')),
            ('studio-digital','benthic',('instrument-knob','instrument-gauge','chrome-text_field')),
            ('flowchart-basic','neutral',('chrome-desktop','instrument-knob','chrome-panel')),
            ('neostudio-macos','neostudio-vscode',('chrome-title_bar','chrome-panel','chrome-tab')),
            ('neostudio-vscode','neostudio-lm-studio',('chrome-title_bar','chrome-panel','chrome-tab'))):
            for probe in probes:self.assertNotEqual(shape(a,probe),shape(b,probe),(a,b,probe))

    def test_studio_windows_states_and_missing_indicators_render(self):
        for name in ('studio-digital','studio-analogue'):
            pack=load_skin_pack(name);chrome=pack.manifest.families['chrome']
            self.assertEqual((chrome['resize_grip'].intrinsic_width,chrome['resize_grip'].intrinsic_height),(32,32))
            model=dict(id='studio',title='Signal lab',active=True)
            for base in (ChartConfig,PillowChartConfig):
                class Config(base):
                    def get_skin_pack(self):return pack
                for presentation in ('normal','maximized','minimized'):
                    result=render(Figure(SkinWindow({**model,'presentation':presentation}),400,240,padding=0),config=Config)
                    self.assertGreater(len(result.data),100)
                outputs=[]
                for state in ('normal','inactive','unavailable','disabled','active'):
                    items=symbol_items(pack,'instrument','lamp',32,32,state)
                    outputs.append(render(Scene(32,32,(Group(items),)),config=Config).data)
                self.assertNotEqual(outputs[1],outputs[2],name)
                self.assertNotEqual(outputs[3],outputs[4],name)
            self.assertEqual(window_layout(pack.manifest,{**model,'width':400,'height':240,'presentation':'maximized'})['controls'][1]['intent'],'restore')
