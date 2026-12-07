"""External semantic roles reach native output and match the browser resolver."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unchartable import load_skin_pack,skin_pack_palette,CodeFigure,Figure,render,ChartConfig,TokenSpan
from unchartable.skin_styles import resolve_skin_styles,continuous_colour,contrast
from dataclasses import replace

class SkinStylesTests(unittest.TestCase):
    def test_external_styles_reach_code_and_diagram(self):
        original=load_skin_pack('skittles')
        manifest=replace(original.manifest,styles={'syntax':{'roles':{'keyword':'#123456'}},'diagram':{'fills':{'class':'#fedcba'}}})
        pack=replace(original,manifest=manifest)
        class Config(ChartConfig):
            def get_skin_pack(self):return pack
            def get_widget_skin(self):return skin_pack_palette(pack)
        image=render(Figure(CodeFigure('def x',tokens=(TokenSpan(0,3,'keyword'),)),300,140),config=Config)
        self.assertIn(b'#123456',image.data)
        self.assertEqual(skin_pack_palette(pack).schematic_style().role_fills['class'],'#fedcba')

    def test_defaults_contrast_scales_and_invalid_styles(self):
        raw=load_skin_pack('dusk').manifest.as_dict()
        style=resolve_skin_styles(raw)
        for role,c in style['syntax']['roles'].items():self.assertGreaterEqual(contrast(c,style['syntax']['background']),4.5)
        self.assertEqual(continuous_colour(style,None,-1,1),style['palette']['missing'])
        for bad in ({'diagram':{'radius':-1}},{'typography':{'code':{'family':'sans-serif'}}},{'syntax':{'roles':{'keyword':'pink'}}},{'unknown':{}}):
            with self.assertRaises(ValueError):resolve_skin_styles({**raw,'styles':bad})

    def test_browser_resolution_matches_python(self):
        node=shutil.which('node')
        if not node:self.skipTest('Node unavailable')
        path=Path(__file__).parents[1]/'js/svg-skin-pack/styles.js'
        for name in ('skittles','benthic','watercolor','dusk','bubble-trouble'):
            raw=load_skin_pack(name).manifest.as_dict()
            raw['styles']={'syntax':{'emphasis_background':'#faefdd'},'palette':{'continuous':[[0,'#000000'],[.4,'#112244'],[1,'#ffffff']]}}
            js="import {resolveStyles,continuousColour} from "+json.dumps(path.as_uri())+";let raw=JSON.parse(process.argv[1]);let s=resolveStyles(raw);console.log(JSON.stringify({styles:s,colours:[null,0,.1,.4,.7,1].map(v=>continuousColour(s,v,0,1))}));"
            result=json.loads(subprocess.check_output([node,'--input-type=module','-e',js,json.dumps(raw)],text=True))
            py=resolve_skin_styles(raw)
            self.assertEqual(result,{'styles':py,'colours':[continuous_colour(py,v,0,1) for v in (None,0,.1,.4,.7,1)]})
