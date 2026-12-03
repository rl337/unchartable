"""Measure supported observation sizes; writes reproducible evidence under build/."""
import json
import platform
import time
import tracemalloc
from pathlib import Path
from unchartable import Chart, Series, render, GaussianScatter


def main():
    results=[]
    for count in (1001,5000):
        x=tuple(i//2 for i in range(count));y=tuple(i%17 for i in range(count))
        chart=Chart(('sample',)*count,(Series('Value',y),),kind='line',x_values=x)
        scatter=GaussianScatter(x,y)
        for name,work in (('line_svg',lambda:render(chart)),('gaussian_grid',scatter.density_grid)):
            tracemalloc.start();start=time.perf_counter();work();elapsed=time.perf_counter()-start
            _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
            results.append(dict(observations=count,operation=name,seconds=elapsed,peak_traced_bytes=peak))
    path=Path('build/benchmarks/observations.json');path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(dict(python=platform.python_version(),platform=platform.platform(),
                                   note='Single runs including allocation tracing; no speedup claim.',results=results),indent=2)+'\n')
    print(path)


if __name__=='__main__': main()
