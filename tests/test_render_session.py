"""Bounded reuse, file invalidation and reproducible raw frames."""
import tempfile
from pathlib import Path
import shutil
import unittest
from unchartable import (create_render_session, ChartConfig, PillowChartConfig, RenderCacheOptions,
    Scene, Text, FontProvider, TextLayout, Chart, Series, Axis, Scale)


class RenderSessionTests(unittest.TestCase):
    def test_cache_bounds_invalidation_and_raw_ownership(self):
        class Config(PillowChartConfig):
            def get_render_cache_options(self): return RenderCacheOptions(2)
        session=create_render_session(Config)
        for value in ('one','two','three'): session.render(Scene(100,60,(Text(2,2,value,'#123456'),)))
        self.assertEqual(session.cache_info()['layouts'],2)
        scene=Scene(100,60,(Text(2,2,'three','#123456'),))
        original=session.render_rgba(scene).tobytes();image=session.render_rgba(scene);image.paste('red',(0,0,100,60))
        self.assertEqual(original,session.render_rgba(scene).tobytes())
        self.assertGreater(session.cache_info()['hits'],0)
        metadata=session.metadata();self.assertIn('sha256',metadata['fonts']['sans-serif/400/normal'][0])
        self.assertEqual(metadata['renderer_options']['scale'],2)
        session.invalidate();self.assertEqual(session.cache_info()['layouts'],0)

    def test_font_file_replacement_changes_shape_and_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'font.ttf';shutil.copy(FontProvider().resolve(),path)
            class Fonts(FontProvider):
                def path(self,family='sans-serif'): return path
            class Config(ChartConfig):
                def get_font_provider_class(self): return Fonts
            session=create_render_session(Config)
            before=session.text.shape('Hello',24).width;digest=session.metadata()['fonts']['sans-serif/400/normal'][0]['sha256']
            shutil.copy(FontProvider().resolve('monospace'),path)
            self.assertNotEqual(before,session.text.shape('Hello',24).width)
            self.assertNotEqual(digest,session.metadata()['fonts']['sans-serif/400/normal'][0]['sha256'])

    def test_snapshot_seeking_is_repeatable(self):
        session=create_render_session(PillowChartConfig)
        doc={'canvas':{'width':160,'height':64},'nodes':[{'id':'t','type':'text','text':'base'}]}
        first=session.snapshot(doc).data
        self.assertNotEqual(first,session.snapshot(doc,state={'t':{'text':'changed'}}).data)
        self.assertEqual(first,session.snapshot(doc,state={}).data)
        doc['nodes'][0]['text']='mutated'
        self.assertNotEqual(first,session.snapshot(doc).data)

    def test_mutable_component_bypasses_layout_cache(self):
        from unchartable import Figure
        class Content:
            text='before'
            def arrange(self,context,width,height): return (Text(0,0,self.text,'#112233'),)
        content=Content();session=create_render_session();figure=Figure(content)
        before=session.render(figure).data
        content.text='after'
        self.assertNotEqual(before,session.render(figure).data)
        self.assertEqual(session.cache_info()['layouts'],0)

    def test_stable_identity_and_chart_skin_invalidation(self):
        from dataclasses import replace
        a=create_render_session();b=create_render_session()
        self.assertEqual(a.metadata(),b.metadata())
        model=Chart(('A','B'),(Series('Value',(1,2)),))
        before=a.render(model).data
        a.charts.chart_layout.skin=replace(a.charts.chart_layout.skin,background='#00ff00')
        self.assertNotEqual(before,a.render(model).data)

    def test_custom_font_identity_and_selection(self):
        class Fonts(FontProvider):
            def __init__(self): self.alternate=False
            def resolve(self,family='sans-serif',weight=400,style='normal'):
                if family=='custom': family='monospace' if self.alternate else 'sans-serif'
                return super().resolve(family,weight,style)
        class Config(ChartConfig):
            def get_font_provider_class(self): return Fonts
        session=create_render_session(Config)
        scene=Scene(200,100,(Text(0,0,'Hello','#123456',family='custom'),))
        before=session.metadata(font_selections=(('custom',400,'normal'),))
        rendered=session.render(scene).data
        session.text.fonts.alternate=True;session.invalidate()
        after=session.metadata(font_selections=(('custom',400,'normal'),))
        self.assertNotEqual(before['font_provider'],after['font_provider'])
        self.assertNotEqual(before['fonts']['custom/400/normal/provider'],after['fonts']['custom/400/normal/provider'])
        self.assertNotEqual(rendered,session.render(scene).data)

    def test_large_code_uses_same_limits_as_convenience_render(self):
        from unchartable import CodeFigure, render, SceneLimits
        code=CodeFigure(('x'*70+'\n')*170,font_size=8,columns=3)
        self.assertEqual(render(code).data,create_render_session().render(code).data)
        class Tight(ChartConfig):
            def get_scene_limits(self): return SceneLimits(max_nodes=1)
        with self.assertRaisesRegex(ValueError,'node budget'):
            create_render_session(Tight).render(Scene(100,100,(Text(0,0,'a','#000000'),Text(0,20,'b','#000000'))))
