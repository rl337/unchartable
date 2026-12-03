"""Migration contracts: native composition retains adapter geometry and semantics."""
from dataclasses import replace
import json
from pathlib import Path
import unittest
from pyiv import get_injector
from unchartable import (ChartConfig, PillowChartConfig, FigureComposer, CompositionOptions,
    Figure, PieChart, AnnotatedFigure, FigureAnnotation, ScientificPanels, PanelSeries,
    ScientificPanel, PanelScale, SocialsChartService, SocialsPanelService, socials_panels,
    socials_skin, create_figure_composer, create_render_session, render, CodeFigure,
    Scene, Chart, Series)
from unchartable.components import LayoutContext


class NativeCompositionTests(unittest.TestCase):
    def test_legacy_and_native_composition_equivalence(self):
        model=PieChart(('A','B'),(2,3))
        for backend in (ChartConfig,PillowChartConfig):
            class Config(backend):
                def get_widget_skin(self): return socials_skin('skittles')
            injector=get_injector(Config)
            old=injector.inject(SocialsChartService)
            native=injector.inject(FigureComposer)
            for side,compact in (('left',True),('right',False),('top',False)):
                with self.subTest(backend=backend.__name__,side=side):
                    settings=dict(title='Measured report',subtitle='Synthetic data',source='Fixture',annotations=side,compact=compact)
                    options=CompositionOptions(side=side,compact=compact,title=settings['title'],subtitle=settings['subtitle'],source=settings['source'])
                    a,b=old.compose(model,settings),native.layout(model,options)
                    self.assertEqual(a,b)
                    self.assertEqual(old.renderer.render(a).data,native.render(model,options).data)
            # The legacy adapter historically accepted whitespace in captions.
            self.assertEqual(old.compose(model,{'title':'One\n two'}),old.compose(model,{'title':'One two'}))
            direct=SocialsChartService(old.renderer,old.charts)
            self.assertEqual(direct.compose(model,{}),old.compose(model,{}))

    def test_native_panels_preserve_bins_masks_scales_and_input_isolation(self):
        document=json.loads((Path(__file__).parent/'fixtures/consumers/socials-panels.json').read_text())
        old=socials_panels(document)
        native=old.to_native()
        self.assertEqual(native.x,(.2,1.8,2.5))
        self.assertEqual(native.panels[1].series[0].values,(30,None,40))
        for backend in (ChartConfig,PillowChartConfig):
            composer=create_figure_composer(backend)
            context=LayoutContext(composer.renderer,composer.charts,composer.skin,composer.graphs,composer)
            self.assertEqual(old.arrange(context,1100,1200),native.arrange(context,1100,1200))
            self.assertEqual(render(Figure(old,1200,1400),config=backend).data,render(Figure(native,1200,1400),config=backend).data)
            self.assertGreaterEqual(composer.layout(native).height,native.minimum_height)
        record=native.document
        record['panels'][0]['series'][0]['values'][0]=999
        self.assertEqual(native.panels[0].series[0].values[0],2)
        # Invalid shares cannot quietly normalize or partly fill a missing bin.
        panel=native.panels[1]
        for values in ((31,None,40),(30,0,40)):
            with self.assertRaises(ValueError):
                replace(native,panels=(replace(panel,series=(replace(panel.series[0],values=values),panel.series[1])),))

    def test_short_custom_palette_all_panel_kinds(self):
        from unchartable import WidgetSkin, Skin
        class ShortSkin(WidgetSkin):
            def chart_skin(self): return Skin(colors=('#4459b8',))
        class Config(ChartConfig):
            def get_widget_skin(self): return ShortSkin()
        doc=json.loads((Path(__file__).parent/'fixtures/consumers/socials-panels.json').read_text())
        model=socials_panels(doc).to_native()
        self.assertTrue(create_figure_composer(Config).render(model).data)

    def test_injected_composer_is_used_by_native_and_adapter(self):
        class Custom(FigureComposer):
            calls=0
            def layout(self,*args,**kwargs):
                type(self).calls+=1
                return super().layout(*args,**kwargs)
        class Config(ChartConfig):
            def get_figure_composer_class(self): return Custom
        render(AnnotatedFigure(PieChart(('A','B'),(2,3))),config=Config)
        self.assertEqual(Custom.calls,1)
        get_injector(Config).inject(SocialsChartService).compose(PieChart(('A','B'),(2,3)),{})
        self.assertEqual(Custom.calls,2)

    def test_single_and_session_dispatch_match(self):
        models=(Chart(('A','B'),(Series('S',(1,2)),)),PieChart(('A','B'),(2,3)),
                Figure(PieChart(('A','B'),(2,3))),Scene(64,64,()),CodeFigure('a = 1'),
                AnnotatedFigure(PieChart(('A','B'),(2,3)),(FigureAnnotation('Note'),)))
        for config in (ChartConfig,PillowChartConfig):
            session=create_render_session(config)
            for model in models:
                with self.subTest(config=config.__name__,model=type(model).__name__):
                    self.assertEqual(render(model,config=config).data,session.render(model).data)

    def test_legacy_session_constructor_and_service_override(self):
        from unchartable import FigureService, RenderSession
        class CustomFigures(FigureService):
            calls=0
            def render(self,value):
                type(self).calls+=1
                return super().render(value)
        class Config(ChartConfig):
            def configure(self):
                super().configure()
                self.register(FigureService,CustomFigures)
        model=PieChart(('A','B'),(2,3))
        render(model,config=Config)
        self.assertEqual(CustomFigures.calls,1)
        session=create_render_session(Config)
        old=RenderSession(session.charts,session.figures,session.scenes,session.snapshots,session.text,session.options)
        self.assertEqual(old.render(model).data,session.render(model).data)
        self.assertIs(session.charts,session.rendering.charts)
        self.assertIs(session.figures,session.rendering.figures)
        self.assertIs(session.scenes,session.rendering.scenes)
