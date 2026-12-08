"""Release batches exercise advertised coverage and real style consumption."""
from dataclasses import replace
from pathlib import Path
import importlib.util
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unchartable import (load_skin_pack,skin_pack_palette,ChartConfig,PillowChartConfig,
    create_figure_service,Figure,render,TypedDiagram,DiagramNode,DiagramEdge,
    DiagramRegion,CodeFigure,TextBlock,Chart,Series)
from unchartable.scene import Text,Group

ROOT=Path(__file__).parents[1]
SOCIALS=('benthic','skittles','watercolor','dusk')


def configured(name,changes,base=ChartConfig):
    original=load_skin_pack(name)
    # Each probe retains the authored palette and changes precisely the requested roles.
    raw=original.manifest.as_dict()
    def merge(a,b):
        for k,v in b.items():
            if isinstance(v,dict):merge(a.setdefault(k,{}),v)
            else:a[k]=v
    merge(raw.setdefault('styles',{}),changes)
    pack=replace(original,manifest=replace(original.manifest,styles=raw['styles']))
    class Config(base):
        def get_skin_pack(self):return pack
        def get_widget_skin(self):return skin_pack_palette(pack)
        def get_skin(self):return self.get_widget_skin().chart_skin()
    return Config


def texts(items):
    return [t for item in items for t in (texts(item.children) if isinstance(item,Group) else [item] if isinstance(item,Text) else [])]


class SkinBatchTests(unittest.TestCase):
    def test_basic_upgrade_preserves_artwork_and_is_repeatable(self):
        from unchartable import bake_svg_skin_pack,SkinPackConfig
        spec=importlib.util.spec_from_file_location('bake_bundled',ROOT/'scripts/bake_bundled_skins.py')
        baker=importlib.util.module_from_spec(spec);spec.loader.exec_module(baker)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            bake_svg_skin_pack(SkinPackConfig('sample','#eeeeee','#111111','#336699'),root,families=('chrome','flowchart'))
            before=json.loads((root/'manifest.json').read_text())
            def legacy():
                return {n.get('id'):ET.tostring(n) for n in ET.parse(root/'skin-defs.svg').getroot().iter() if n.tag.endswith('symbol') and (n.get('id','').startswith(('chrome-window','flowchart-')) or n.get('id')=='chrome-button')}
            ET.register_namespace('','http://www.w3.org/2000/svg')
            old=legacy();baker.upgrade_basic(root)
            after=json.loads((root/'manifest.json').read_text())
            self.assertEqual(old,legacy())
            self.assertEqual(after['families']['chrome']['window'],before['families']['chrome']['window'])
            self.assertEqual(after['families']['flowchart'],before['families']['flowchart'])
            self.assertEqual(after['profile'],'desktop-instruments-v1')
            first={p.name:p.read_bytes() for p in root.iterdir()}
            baker.upgrade_basic(root)
            self.assertEqual(first,{p.name:p.read_bytes() for p in root.iterdir()})
        for name in ('neutral','aqua','flowchart-basic'):
            self.assertEqual(load_skin_pack(name).manifest.profile,'desktop-instruments-v1')

    def test_socials_diagram_mutations_reach_svg_and_png(self):
        model=TypedDiagram((DiagramNode('a','Account',fields=('value: int',),selected=True),DiagramNode('b','Record')), (DiagramEdge('a','b',label='owns'),),title='Shared diagram')
        probes=(('edge_width',{'diagram':{'edge_width':1}},{'diagram':{'edge_width':5}}),
                ('selection',{'diagram':{'selection':'#ff0000'}},{'diagram':{'selection':'#00ff00'}}),
                ('label_background',{'diagram':{'label_background':'#ffffee'}},{'diagram':{'label_background':'#ddddff'}}),
                ('card_size',{'typography':{'card':{'size':12}}},{'typography':{'card':{'size':24}}}),
                ('card_leading',{'typography':{'card':{'line_height':1}}},{'typography':{'card':{'line_height':3}}}),
                ('title',{'typography':{'title':{'family':'sans-serif'}}},{'typography':{'title':{'family':'serif'}}}))
        for name in SOCIALS:
            for role,a,b in probes:
                for base in (ChartConfig,PillowChartConfig):
                    with self.subTest(skin=name,role=role,backend=base.__name__):
                        outputs=[render(Figure(model,1400,900),config=configured(name,change,base)).data for change in (a,b)]
                        self.assertNotEqual(*outputs)
        with self.assertRaises(ValueError):DiagramNode('a','A',selected='yes')

    def test_socials_radial_fill_and_code_prefix_metrics(self):
        regions=(DiagramRegion('left','Left',('a',)),DiagramRegion('right','Right',('b',)))
        model=TypedDiagram((DiagramNode('a','A'),DiagramNode('b','B')),regions=regions,region_layout='radial')
        code=CodeFigure('value = 123456789\nprint(value)',line_numbers=True,wrap=True,emphasis_lines=(1,))
        for name in SOCIALS:
            for base in (ChartConfig,PillowChartConfig):
                fills=[render(Figure(model,1800,1400),config=configured(name,{'diagram':{'fills':{'region':c}}},base)).data for c in ('#112233','#445566')]
                self.assertNotEqual(*fills)
                outputs=[render(Figure(code,500,400),config=configured(name,{'typography':{'line_number':{'size':size,'line_height':2}}},base)).data for size in (12,24)]
                self.assertNotEqual(*outputs)
            self.assertEqual(code.source,'value = 123456789\nprint(value)')

    def test_chart_and_text_roles_reach_output(self):
        chart=Chart(('One','Two'),(Series('Values',(1,2)),),title='A chart')
        for name in SOCIALS:
            for role in ('axis','legend','title'):
                outputs=[render(chart,config=configured(name,{'typography':{role:{'size':size}}})).data for size in (12,24)]
                self.assertNotEqual(*outputs,(name,role))
            for role in ('body','subtitle','menu','caption','source'):
                outputs=[render(Figure(TextBlock('Portable text role',role=role),500,200),config=configured(name,{'typography':{role:{'family':family,'weight':700}}})).data for family in ('sans-serif','serif')]
                self.assertNotEqual(*outputs,(name,role))

    def test_every_socials_syntax_role_changes_both_outputs(self):
        from unchartable import TokenSpan
        from unchartable.skin_styles import SYNTAX_ROLES
        for name in SOCIALS:
            for role in SYNTAX_ROLES:
                model=CodeFigure('x',tokens=(TokenSpan(0,1,role),),emphasis_lines=(1,))
                for base in (ChartConfig,PillowChartConfig):
                    outputs=[render(Figure(model,180,110),config=configured(name,{'syntax':{'roles':{role:colour}}},base)).data for colour in ('#ff00ff','#00ffff')]
                    self.assertNotEqual(*outputs,(name,role,base))

    def test_emphasis_mark_and_underline_use_emphasis_background(self):
        from unchartable.skin_styles import contrast,resolve_skin_styles
        from unchartable.scene import Rectangle,Polyline
        cfg=configured('skittles',{'syntax':{'background':'#ffffff','emphasis_background':'#000000','emphasis':'#111111','roles':{'keyword':'#111111'}}})
        styles=resolve_skin_styles(cfg().get_skin_pack().manifest)
        self.assertGreaterEqual(contrast(styles['syntax']['emphasis_marker'],'#000000'),4.5)
        figure=Figure(CodeFigure('x',emphasis_lines=(1,),emphasis_ranges=((0,1),)),240,140)
        scene=create_figure_service(cfg).layout(figure)
        def flatten(items):
            return [part for item in items for part in (flatten(item.children) if isinstance(item,Group) else [item])]
        marks=[i for i in flatten(scene.items) if isinstance(i,Rectangle) and i.width==3 or isinstance(i,Polyline)]
        self.assertGreaterEqual(len(marks),2)
        for mark in marks:self.assertGreaterEqual(contrast(mark.fill if isinstance(mark,Rectangle) else mark.stroke,'#000000'),4.5)


class DesktopBatchTests(unittest.TestCase):
    def test_authored_control_colours_and_window_titles(self):
        from unchartable.window_contract import SkinWindow
        from unchartable.skin_widgets import symbol_items
        from unchartable.skin_styles import resolve_skin_styles,contrast
        from unchartable.window_contract import window_layout
        names=('neostudio-macos','neostudio-linux','neostudio-vscode','neostudio-lm-studio','bubble-trouble')
        for name in names:
            pack=load_skin_pack(name)
            styles=resolve_skin_styles(pack.manifest)
            for active in (False,True):
                class Config(ChartConfig):
                    def get_skin_pack(self):return pack
                output=render(Figure(SkinWindow(dict(id='os',title='Workbench',active=active)),400,240,padding=0),config=Config).data
                self.assertTrue(output)
            plan=window_layout(pack.manifest,dict(id='os',width=400,height=240,presentation='maximized'))
            self.assertIn('restore',[c['intent'] for c in plan['controls']])
            self.assertEqual(styles['window']['side'],'left' if name in ('neostudio-macos','neostudio-vscode','neostudio-lm-studio') else 'right')
            if name.startswith('neostudio-') and name!='neostudio-linux':
                for state in ('hover','pressed','active','inactive','disabled'):
                    items=symbol_items(pack,'chrome','title_close',20,20,state)
                    self.assertIn('#a5a5a5' if state in ('inactive','disabled') else '#ff5f57',repr(items))
                self.assertEqual(pack.manifest.as_dict()['families']['chrome']['title_close']['state_group'],'window_controls')
