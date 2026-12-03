"""Reproducible cold/warm time and traced-memory diagnostics; no speedup target."""
import json
import platform
from pathlib import Path
import time
import tracemalloc
from unchartable import (create_render_session, PillowChartConfig, Scene, Text,
                         Chart, Series, Axis, Scale)


def main():
    output={'environment':{'python':platform.python_version(),'platform':platform.platform()},
            'note':'Five samples per case; allocation tracing enabled. Cold includes service construction and explicitly cleared font caches. Warm uses one session. No timing assertion.',
            'results':[]}
    for case in ('fixed_scene','changing_text','changing_series','snapshot_seek'):
        for phase in ('cold','warm'):
            session=create_render_session(PillowChartConfig)
            base={'canvas':{'width':320,'height':100},'nodes':[{'id':'t','type':'text','text':'Base','font_size':24}]}
            states=({}, {'t':{'text':'Changed'}}, {}, {'t':{'text':'Changed again'}}, {})
            times=[];peaks=[];first=None
            for i in range(5):
                if phase=='cold': session.invalidate()
                tracemalloc.start();start=time.perf_counter()
                if phase=='cold': session=create_render_session(PillowChartConfig)
                if case=='snapshot_seek': result=session.snapshot(base,state=states[i],raw=True)
                elif case=='changing_series':
                    model=Chart(('A','B','C'),(Series('Value',(1,i+2,8)),),width=500,height=360,y_axis=Axis(scale=Scale(domain=(0,10))))
                    result=session.render_rgba(model)
                else:
                    text='Fixed' if case=='fixed_scene' else f'Frame {i}'
                    result=session.render_rgba(Scene(320,100,(Text(20,20,text,'#4459b8',24),)))
                times.append(time.perf_counter()-start);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
                if case=='snapshot_seek' and i==0: first=result.tobytes()
                if case=='snapshot_seek' and i in (2,4): assert result.tobytes()==first
            output['results'].append({'case':case,'phase':phase,'seconds':times,'peak_traced_bytes':peaks,'cache':session.cache_info()})
            output['identity']=session.metadata()
            print(case, phase, 'complete', flush=True)
    destination=Path('build/benchmarks/render-session.json');destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(output,indent=2)+'\n')
    print(destination)

if __name__=='__main__': main()
