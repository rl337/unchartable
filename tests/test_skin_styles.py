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
            js="import {resolveStyles,continuousColour} from "+json.dumps(path.as_uri())+";let input='';for await(const chunk of process.stdin)input+=chunk;let raw=JSON.parse(input);let s=resolveStyles(raw);console.log(JSON.stringify({styles:s,colours:[null,0,.1,.4,.7,1].map(v=>continuousColour(s,v,0,1))}));"
            result=json.loads(subprocess.check_output([node,'--input-type=module','-e',js],input=json.dumps(raw),text=True))
            py=resolve_skin_styles(raw)
            self.assertEqual(result,{'styles':py,'colours':[continuous_colour(py,v,0,1) for v in (None,0,.1,.4,.7,1)]})

    def test_edge_width_changes_rendered_strokes_without_changing_routes(self):
        from unchartable import DiagramNode,DiagramEdge,TypedDiagram,PillowChartConfig,create_figure_service
        from unchartable.typed_diagram_layout import plan_typed,relationship_geometry
        original=load_skin_pack('skittles')
        model=TypedDiagram((DiagramNode('a','A'),DiagramNode('b','B')),(DiagramEdge('a','b','inheritance'),),show_relation_labels=False)
        outputs={};plans=[]
        for width in (1,5):
            pack=replace(original,manifest=replace(original.manifest,styles={'diagram':{'edge_width':width}}))
            skin=skin_pack_palette(pack)
            class Config(ChartConfig):
                def get_widget_skin(self):return skin
            plans.append(plan_typed(model,create_figure_service(Config).graphs,1200,800)[:2])
            for relation in ('association','inheritance','composition','implementation','dependency','observation','binding'):
                strokes=relationship_geometry(((100,100),(500,100)),relation,skin.schematic_style())
                self.assertTrue(all(item.width==width for item in strokes),relation)
                if relation=='inheritance':self.assertIsNone(strokes[0].fill)
                if relation=='composition':self.assertIsNotNone(strokes[0].fill)
                if relation in ('implementation','dependency','observation','binding'):self.assertGreater(len(strokes),2)
            for base in (ChartConfig,PillowChartConfig):
                class RenderConfig(base):
                    def get_widget_skin(self):return skin
                outputs[width,base]=render(Figure(model,1200,800),config=RenderConfig).data
        self.assertEqual(plans[0],plans[1])
        for base in (ChartConfig,PillowChartConfig):self.assertNotEqual(outputs[1,base],outputs[5,base])

    def test_card_size_changes_layout_and_both_outputs_independently_of_diagram_size(self):
        from unchartable import DiagramNode,TypedDiagram,PillowChartConfig,create_figure_service
        from unchartable.typed_diagram_layout import measure,node_items
        original=load_skin_pack('skittles');outputs={};sizes={}
        for size in (12,24):
            pack=replace(original,manifest=replace(original.manifest,styles={'typography':{'card':{'size':size},'diagram':{'size':18}}}))
            skin=skin_pack_palette(pack)
            class Config(ChartConfig):
                def get_widget_skin(self):return skin
            renderer=create_figure_service(Config).graphs.renderer;paint=skin.schematic_style()
            for kind in ('class','interface','provider','process'):
                node=DiagramNode('a','A long declaration',kind,fields=('value: float',) if kind!='process' else ())
                sizes[size,kind]=measure(node,renderer,paint)
                text=[x for x in node_items(node,(0,0,*sizes[size,kind]),paint).children if hasattr(x,'text')]
                self.assertEqual(next(t for t in text if t.text==node.label).size,size if kind!='process' else 18)
            model=TypedDiagram((DiagramNode('a','A long declaration',fields=('value: float',)),),())
            for base in (ChartConfig,PillowChartConfig):
                class RenderConfig(base):
                    def get_widget_skin(self):return skin
                outputs[size,base]=render(Figure(model,1200,800),config=RenderConfig).data
        for kind in ('class','interface','provider'):
            self.assertGreater(sizes[24,kind][0],sizes[12,kind][0]);self.assertGreater(sizes[24,kind][1],sizes[12,kind][1])
        self.assertEqual(sizes[12,'process'],sizes[24,'process'])
        for base in (ChartConfig,PillowChartConfig):self.assertNotEqual(outputs[12,base],outputs[24,base])
