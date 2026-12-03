"""Native composition roots work without retired application adapters."""
import importlib.util
import unittest
from pyiv import get_injector
import unchartable as u


class NativeServiceWiringTests(unittest.TestCase):
    def test_retired_modules_exports_and_hooks_are_absent(self):
        for module in ('compat','socials_adapter','socials_panels','submediant_adapter',
                       'submediant_graph','neostudio_adapter'):
            self.assertIsNone(importlib.util.find_spec('unchartable.'+module))
        for name in ('SocialsChartService','SocialsPanelService','socials_chart',
                     'socials_panels','socials_skin','socials_diagram','SubmediantDiagramService',
                     'submediant_skin','studio_graph','component_graph','NeoStudioSceneService'):
            self.assertFalse(hasattr(u,name),name)
            self.assertNotIn(name,u.__all__)
        for name in ('socials','socials_panel','submediant','neostudio'):
            self.assertFalse(hasattr(u.ChartConfig,f'get_{name}_service_class'))

    def test_native_snapshot_override_and_base_relative_reset(self):
        class Custom(u.ResolvedSceneService):
            calls=0
            def layout(self,*args,**kwargs):
                type(self).calls+=1
                return super().layout(*args,**kwargs)
        document={'canvas':{'width':100,'height':80},'nodes':[
            {'id':'label','type':'text','text':'Base','font_size':18}]}
        for backend in (u.ChartConfig,u.PillowChartConfig):
            class Config(backend):
                def get_resolved_scene_service_class(self):return Custom
            injector=get_injector(Config)
            self.assertIsInstance(injector.inject(u.ResolvedSceneService),Custom)
            session=injector.inject(u.RenderSession)
            self.assertIsInstance(session.snapshots,Custom)
            base=session.snapshots.layout(document)
            changed=session.snapshots.layout(document,state={'label':{'text':'Changed'}})
            self.assertNotEqual(base,changed)
            self.assertEqual(base,session.snapshots.layout(document,state={}))
            self.assertTrue(session.render(base).data)
            if backend is u.PillowChartConfig:
                self.assertEqual(session.render_rgba(base).size,(100,80))
        self.assertEqual(Custom.calls,6)
