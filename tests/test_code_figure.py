"""Literal cell order, token state, emphasis and contrast acceptance."""
import unittest
import xml.etree.ElementTree as ET
from unchartable import CodeFigure, TokenSpan, render, Figure, create_figure_service, PillowChartConfig, palette_skin
from unchartable.components import LayoutContext
from unchartable.code_figure import contrast
from unchartable.scene import Text


class CodeFigureTests(unittest.TestCase):
    def setUp(self):
        service=create_figure_service()
        self.ctx=LayoutContext(service.renderer,service.chart_layout,service.skin,service.graphs)

    def test_literal_grid_tabs_blank_lines_and_columns(self):
        for source in ('a\t= 1\n\nprint(a)\n','```python\n# title\n- [ ] task\n```','a:\n  b: 3\n  c: 4','+---+\n| X |\n+---+'):
            for columns in (1,2,3):
                model=CodeFigure(source,columns=columns,line_numbers=True)
                rows,cell,gutter,width=model.rows(self.ctx,1000)
                self.assertEqual([''.join(c for c,_,_ in row[2]) for row in rows],source.expandtabs(4).split('\n'))
                self.assertEqual([r[0] for r in rows],list(range(1,len(source.split('\n'))+1)))
                scene=model.arrange(self.ctx,1000,model.preferred_height(self.ctx,1000))
                for config in (None,PillowChartConfig):
                    kwargs={} if config is None else {'config':config}
                    self.assertTrue(render(model,**kwargs).data)
        svg=ET.fromstring(render(CodeFigure('short')).data)
        self.assertLess(int(svg.attrib['height']),200)

    def test_tokens_survive_wrap_and_columns(self):
        source='s = """long\nstring with many cells\nend"""'
        model=CodeFigure(source,tokens=(TokenSpan(4,len(source),'string'),),columns=2,wrap=True,emphasis_lines=(2,),emphasis_ranges=((4,8),))
        rows,*_=model.rows(self.ctx,320)
        self.assertTrue(any(continued for _,continued,_ in rows))
        for _,_,cells in rows:
            for char,role,offset in cells: self.assertEqual(role,'string' if offset>=4 else 'text')
        self.assertEqual(''.join(c for _,_,cells in rows for c,_,_ in cells),source.replace('\n',''))
        with self.assertRaises(ValueError): CodeFigure(source).arrange(self.ctx,50,500)
        for bad in ('x\r\ny','😀','x\u0301'):
            with self.assertRaises(ValueError): CodeFigure(bad)
        with self.assertRaises(ValueError): CodeFigure('abc',tokens=(TokenSpan(0,2),TokenSpan(1,3)))

    def test_all_palette_text_meets_contrast(self):
        for name in ('benthic','dusk','watercolor','skittles'):
            ctx=LayoutContext(self.ctx.renderer,self.ctx.charts,palette_skin(name),self.ctx.graphs)
            model=CodeFigure('abcdefg',tokens=tuple(TokenSpan(i,i+1,role) for i,role in enumerate(('text','comment','keyword','string','number','entity','punctuation'))))
            items=model.arrange(ctx,500,100)
            for item in items:
                if isinstance(item,Text): self.assertGreaterEqual(contrast(item.fill,ctx.skin.chart_skin().background),4.5)

    def test_optional_grammar_preserves_multiline_state(self):
        from unchartable import syntax_spans
        try: import pygments
        except ImportError: self.skipTest('Optional syntax extra not installed')
        source='value = """first\nsecond\nthird"""\nprint(value)'
        tokens=syntax_spans(source,'python')
        self.assertEqual(''.join(source[t.start:t.end] for t in tokens),source)
        model=CodeFigure(source,tokens=tokens,columns=3,wrap=True)
        rows,*_=model.rows(self.ctx,700)
        self.assertTrue(all(role=='string' for c,role,offset in rows[1][2]))
        self.assertTrue(render(model).data)
