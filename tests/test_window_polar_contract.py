"""Window plans and signed polar paths preserve semantic state across backends."""
import json,subprocess,shutil,unittest,math
from pathlib import Path
from unchartable import load_skin_pack,Figure,render,ChartConfig,PillowChartConfig,TextBlock
from unchartable.window_contract import window_layout,SkinWindow
from unchartable.signed_polar import signed_polar_paths,SignedPolar

class WindowPolarTests(unittest.TestCase):
    def test_window_plan_and_render(self):
        pack=load_skin_pack('studio-digital');model=dict(id='editor',title='Code',width=400,height=240,presentation='maximized',active=True)
        plan=window_layout(pack.manifest,model)
        control=next(c for c in plan['controls'] if c['intent']=='restore');self.assertEqual(control['id'],'editor/maximize')
        self.assertEqual(model['presentation'],'maximized')
        for base in (ChartConfig,PillowChartConfig):
            class Config(base):
                def get_skin_pack(self):return pack
            self.assertGreater(len(render(Figure(SkinWindow(model,TextBlock('Host state')),400,240,padding=0),config=Config).data),100)
        for presentation in ('minimized','normal'):
            self.assertGreater(len(render(Figure(SkinWindow({**model,'presentation':presentation,'focused':True}),400,240,padding=0),config=Config).data),100)
        node=shutil.which('node')
        if node:
            module=(Path(__file__).parents[1]/'js/svg-skin-pack/windows.js').as_uri()
            js='import {windowLayout} from '+json.dumps(module)+';console.log(JSON.stringify(windowLayout(JSON.parse(process.argv[1]),JSON.parse(process.argv[2]))));'
            other=json.loads(subprocess.check_output([node,'--input-type=module','-e',js,json.dumps(pack.manifest.as_dict()),json.dumps(model)],text=True));self.assertEqual(plan,other)

    def test_signed_lobes_and_missing_intervals(self):
        samples=tuple((a,None if a==180 else math.cos(math.radians(a))) for a in range(0,361,15))
        gap=signed_polar_paths(((0,1),(90,1),(90,None),(90,1),(180,1)),1)
        self.assertEqual(len(gap),2)
        paths=signed_polar_paths(samples,1)
        self.assertEqual({p['negative'] for p in paths},{True,False})
        self.assertTrue(any((0.,0.) in p['points'] for p in paths))
        for base in (ChartConfig,PillowChartConfig):self.assertGreater(len(render(Figure(SignedPolar(samples),400,400),config=base).data),100)
        node=shutil.which('node')
        if node:
            module=(Path(__file__).parents[1]/'js/svg-skin-pack/polar.js').as_uri()
            js='import {signedPolarPaths} from '+json.dumps(module)+';console.log(JSON.stringify(signedPolarPaths(JSON.parse(process.argv[1]),1)));'
            other=json.loads(subprocess.check_output([node,'--input-type=module','-e',js,json.dumps(samples)],text=True))
            self.assertEqual(len(paths),len(other))
            for a,b in zip(paths,other):
                self.assertEqual(a['negative'],b['negative'])
                for p,q in zip(a['points'],b['points']):
                    for x,y in zip(p,q):self.assertAlmostEqual(x,y,places=12)
